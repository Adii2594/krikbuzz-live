import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Lock, Target, Trophy, CheckCircle2 } from "lucide-react";
import { matchApi } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

const BUCKETS = [
  { id: "0-5", label: "0–5 Runs", hint: "Tight over" },
  { id: "6-10", label: "6–10 Runs", hint: "Steady scoring" },
  { id: "11+", label: "11+ Runs", hint: "Big over" },
];

export default function PredictionPanel({ matchId, refreshTrigger = 0 }) {
  const { isAuthenticated } = useAuth();
  const { showToast } = useToast();
  const [state, setState] = useState(null);
  const [selectedBucket, setSelectedBucket] = useState("6-10");
  const [submitting, setSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadPredictions = useCallback(async () => {
    try {
      const data = await matchApi.predictions(matchId);
      setState(data);
      setError("");
    } catch (err) {
      setError(err.userMessage || "Failed to load predictions.");
    } finally {
      setLoading(false);
    }
  }, [matchId]);

  useEffect(() => {
    loadPredictions();
  }, [loadPredictions, refreshTrigger]);

  const openPredExists = state?.predictions?.some(
    (p) =>
      p.innings === state.current_innings &&
      p.over_number === state.open_over_number
  );

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!state?.is_open || !state?.open_over_number) return;
    setSubmitting(true);
    setError("");
    try {
      await matchApi.submitPrediction(matchId, {
        innings: state.current_innings,
        over_number: state.open_over_number,
        bucket: selectedBucket,
      });
      showToast(
        `Prediction locked for Over ${state.open_over_number}: ${selectedBucket} runs`,
        "success"
      );
      await loadPredictions();
    } catch (err) {
      setError(err.userMessage || "Could not submit prediction.");
      showToast(err.userMessage || "Prediction rejected", "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="card-surface p-5 space-y-5">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h2 className="font-display font-bold text-base text-white flex items-center gap-2">
            <Target className="h-4 w-4 text-pitch-400" />
            Next-Over Predictions
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Exact: <span className="text-pitch-400 font-semibold">+10 pts</span> •
            Adjacent: <span className="text-sky-300 font-semibold">+3 pts</span>
          </p>
        </div>
        {isAuthenticated && (
          <div className="rounded-xl bg-navy-800 border border-navy-700 px-3 py-1.5 text-right">
            <p className="text-[10px] uppercase text-slate-400">Your Points</p>
            <p className="font-mono text-sm font-bold text-pitch-400 tabular-nums">
              {state?.total_points ?? 0}
            </p>
          </div>
        )}
      </div>

      {loading ? (
        <div className="h-28 rounded-xl bg-navy-800/60 animate-pulse" />
      ) : !isAuthenticated ? (
        <div className="rounded-xl border border-navy-700 bg-navy-950/60 p-4 text-center space-y-3">
          <p className="text-sm text-slate-300">
            Log in to predict next-over runs and climb the match leaderboard.
          </p>
          <div className="flex justify-center gap-2">
            <Link to="/login" className="btn-secondary !py-1.5 text-xs">
              Log in
            </Link>
            <Link to="/signup" className="btn-primary !py-1.5 text-xs">
              Sign up
            </Link>
          </div>
        </div>
      ) : state?.is_open && state?.open_over_number ? (
        openPredExists ? (
          <div className="rounded-xl border border-pitch-500/40 bg-pitch-500/10 p-4 flex items-center gap-3">
            <CheckCircle2 className="h-5 w-5 text-pitch-400 shrink-0" />
            <div className="text-sm">
              <p className="font-semibold text-pitch-400">
                Prediction locked for Over {state.open_over_number}
              </p>
              <p className="text-xs text-slate-300 mt-0.5">
                Points will be awarded automatically once Over {state.open_over_number} finishes.
              </p>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-3">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-slate-200">
                Predict Innings {state.current_innings}, Over {state.open_over_number}
              </span>
              <span className="text-pitch-400 font-medium">Open until first ball</span>
            </div>

            <div className="grid grid-cols-3 gap-2">
              {BUCKETS.map((b) => {
                const active = selectedBucket === b.id;
                return (
                  <button
                    type="button"
                    key={b.id}
                    onClick={() => setSelectedBucket(b.id)}
                    className={`rounded-xl border p-3 text-center transition ${
                      active
                        ? "border-pitch-500 bg-pitch-500/20 text-white shadow-lg shadow-pitch-500/10"
                        : "border-navy-700 bg-navy-950/60 text-slate-300 hover:border-navy-500"
                    }`}
                  >
                    <p className="font-mono text-sm font-bold">{b.label}</p>
                    <p className="text-[10px] text-slate-400 mt-0.5">{b.hint}</p>
                  </button>
                );
              })}
            </div>

            {error && (
              <p role="alert" className="text-xs text-rose-400 bg-rose-500/10 border border-rose-500/30 rounded-lg px-3 py-2">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="btn-primary w-full"
            >
              {submitting
                ? "Submitting…"
                : `Submit Prediction (${selectedBucket})`}
            </button>
          </form>
        )
      ) : (
        <div className="rounded-xl border border-navy-700 bg-navy-950/60 p-4 flex items-center gap-3 text-sm text-slate-400">
          <Lock className="h-4 w-4 shrink-0" />
          <span>{state?.lock_reason || "Predictions are currently locked."}</span>
        </div>
      )}

      {/* Prediction History */}
      {isAuthenticated && (
        <div className="space-y-2 pt-2 border-t border-navy-800">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
            <Trophy className="h-3.5 w-3.5 text-amber-400" />
            Your Prediction History
          </h3>
          {!state?.predictions?.length ? (
            <p className="text-xs text-slate-500 py-2">
              No predictions submitted for this match yet.
            </p>
          ) : (
            <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
              {state.predictions.map((pred) => (
                <div
                  key={pred.id}
                  className="flex items-center justify-between rounded-xl border border-navy-800 bg-navy-950/60 px-3 py-2 text-xs"
                >
                  <div>
                    <span className="font-semibold text-slate-200">
                      Inn {pred.innings} • Ov {pred.over_number}
                    </span>
                    <span className="ml-2 font-mono text-pitch-400">
                      Pick: {pred.bucket}
                    </span>
                  </div>
                  <div className="text-right">
                    {pred.status === "scored" ? (
                      <span
                        className={`font-mono font-bold ${
                          pred.points === 10
                            ? "text-pitch-400"
                            : pred.points === 3
                            ? "text-sky-300"
                            : "text-slate-400"
                        }`}
                      >
                        {pred.actual_runs} runs • +{pred.points} pts
                      </span>
                    ) : (
                      <span className="text-amber-300 font-medium">Pending</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
