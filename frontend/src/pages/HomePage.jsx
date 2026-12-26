import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  MessageSquare,
  Sparkles,
  Target,
  Trophy,
  Zap,
} from "lucide-react";
import { matchApi } from "../api/client";
import MatchCard from "../components/MatchCard";
import TeamBadge from "../components/TeamBadge";
import { MatchCardSkeleton } from "../components/Skeletons";

export default function HomePage() {
  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    matchApi
      .list()
      .then((data) => {
        if (active) setMatches(data);
      })
      .catch((err) => {
        if (active) setError(err.userMessage || "Failed to load matches.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const liveMatches = matches.filter((m) => m.status === "live");
  const upcomingMatches = matches.filter((m) => m.status === "upcoming");
  const completedMatches = matches.filter((m) => m.status === "completed");
  const featured = liveMatches[0] || matches[0];
  const featuredInn = featured?.innings_scores?.find(
    (i) => i.innings_number === featured.current_innings
  );

  return (
    <div className="space-y-10">
      {/* Hero / Featured Live Match */}
      <section className="relative overflow-hidden rounded-3xl border border-navy-700/70 bg-gradient-to-br from-navy-900 via-navy-900 to-navy-950 p-6 sm:p-10 shadow-2xl">
        <div className="absolute -right-20 -top-20 h-72 w-72 rounded-full bg-pitch-500/10 blur-3xl pointer-events-none" />
        <div className="absolute -left-20 -bottom-20 h-60 w-60 rounded-full bg-sky-500/10 blur-3xl pointer-events-none" />

        <div className="relative grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-5">
            <div className="inline-flex items-center gap-2 rounded-full border border-pitch-500/30 bg-pitch-500/10 px-3 py-1 text-xs font-semibold text-pitch-400">
              <Zap className="h-3.5 w-3.5" />
              Sub-Second Real-Time Cricket Match Centre
            </div>
            <h1 className="text-3xl sm:text-5xl font-display font-bold text-white tracking-tight leading-tight">
              Every ball, every over,{" "}
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-pitch-400 to-sky-400">
                streamed live.
              </span>
            </h1>
            <p className="text-slate-300 text-sm sm:text-base max-w-xl leading-relaxed">
              Follow ball-by-ball WebSocket updates backed by Redis Pub/Sub and
              PostgreSQL. Predict upcoming overs, compete on the live leaderboard,
              chat with fans under AI moderation, and ask grounded questions directly
              from match data.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link
                to={`/matches/${featured?.id || "demo"}`}
                className="btn-primary !px-5 !py-3 text-sm shadow-lg shadow-pitch-500/20"
              >
                <Activity className="h-4 w-4" />
                Enter Live Match Centre
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/signup" className="btn-secondary !px-5 !py-3 text-sm">
                Create Free Account
              </Link>
            </div>
          </div>

          {/* Featured Match Spotlight Card */}
          <div className="lg:col-span-5">
            {loading ? (
              <MatchCardSkeleton />
            ) : featured ? (
              <Link
                to={`/matches/${featured.id}`}
                className="block rounded-2xl border border-pitch-500/40 bg-navy-950/90 p-6 space-y-5 hover:border-pitch-400 transition shadow-xl group"
              >
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    Featured Match
                  </span>
                  {featured.status === "live" && (
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-rose-500/20 border border-rose-500/40 px-2.5 py-0.5 text-[11px] font-bold uppercase text-rose-400">
                      <span className="h-2 w-2 rounded-full bg-rose-500 animate-pulse-live" />
                      Live Now
                    </span>
                  )}
                </div>

                <div className="flex items-center justify-between gap-4">
                  <div className="flex items-center gap-3">
                    <TeamBadge shortCode={featured.team_a_short} size="lg" />
                    <div>
                      <p className="font-display font-bold text-lg text-white">
                        {featured.team_a_short}
                      </p>
                      <p className="text-xs text-slate-400">{featured.team_a}</p>
                    </div>
                  </div>
                  <span className="text-xs font-mono text-slate-500">VS</span>
                  <div className="flex items-center gap-3 text-right">
                    <div>
                      <p className="font-display font-bold text-lg text-white">
                        {featured.team_b_short}
                      </p>
                      <p className="text-xs text-slate-400">{featured.team_b}</p>
                    </div>
                    <TeamBadge shortCode={featured.team_b_short} size="lg" />
                  </div>
                </div>

                <div className="rounded-xl bg-navy-900 border border-navy-800 p-4 flex items-center justify-between">
                  <div>
                    <p className="text-[10px] uppercase tracking-wider text-slate-400">
                      {featuredInn?.batting_team || featured.team_a} Score
                    </p>
                    <p className="text-3xl font-display font-bold text-white tabular-nums">
                      {featuredInn?.total_runs ?? 0}/{featuredInn?.total_wickets ?? 0}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="font-mono text-sm font-bold text-pitch-400 tabular-nums">
                      {featuredInn?.overs_display ?? "0.0"} ov
                    </p>
                    <p className="text-xs text-slate-400">
                      CRR {Number(featuredInn?.run_rate ?? 0).toFixed(2)}
                    </p>
                  </div>
                </div>

                <div className="flex items-center justify-between text-xs font-semibold text-pitch-400">
                  <span>Open Live Scorecard & Commentary</span>
                  <ArrowRight className="h-4 w-4 group-hover:translate-x-1 transition" />
                </div>
              </Link>
            ) : (
              <div className="card-surface p-6 text-center text-sm text-slate-400">
                No matches available yet.
              </div>
            )}
          </div>
        </div>
      </section>

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300"
        >
          {error}
        </div>
      )}

      {/* Feature Highlights */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          {
            icon: Activity,
            title: "Live WebSockets",
            desc: "Replay-safe Redis Pub/Sub ball delivery with automatic reconnect.",
          },
          {
            icon: Target,
            title: "Over Predictions",
            desc: "Predict 0–5, 6–10, or 11+ runs before every over locks.",
          },
          {
            icon: MessageSquare,
            title: "Moderated Fan Chat",
            desc: "Real-time chat protected by Redis rate limiting and AI safety.",
          },
          {
            icon: Sparkles,
            title: "Ask the Match AI",
            desc: "Verified Q&A answers grounded strictly in stored match stats.",
          },
        ].map(({ icon: Icon, title, desc }) => (
          <div key={title} className="card-surface p-4 flex items-start gap-3">
            <div className="h-9 w-9 rounded-xl bg-pitch-500/15 border border-pitch-500/30 flex items-center justify-center shrink-0">
              <Icon className="h-4 w-4 text-pitch-400" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-white">{title}</h3>
              <p className="text-xs text-slate-400 mt-0.5 leading-relaxed">{desc}</p>
            </div>
          </div>
        ))}
      </section>

      {/* Live Matches */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-display font-bold text-white flex items-center gap-2">
            <span className="h-2.5 w-2.5 rounded-full bg-rose-500 animate-pulse-live" />
            Live Matches
          </h2>
          <Link to="/leaderboard" className="text-xs font-semibold text-pitch-400 hover:underline flex items-center gap-1">
            <Trophy className="h-3.5 w-3.5" />
            View Leaderboard
          </Link>
        </div>
        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            <MatchCardSkeleton />
            <MatchCardSkeleton />
          </div>
        ) : liveMatches.length === 0 ? (
          <div className="card-surface p-6 text-sm text-slate-400">
            No live matches right now. Admins can start the demo simulator anytime.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {liveMatches.map((m) => (
              <MatchCard key={m.id} match={m} />
            ))}
          </div>
        )}
      </section>

      {/* Upcoming & Completed */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <section className="space-y-4">
          <h2 className="text-lg font-display font-bold text-white">Upcoming Matches</h2>
          {upcomingMatches.length === 0 ? (
            <div className="card-surface p-5 text-sm text-slate-500">No upcoming fixtures scheduled.</div>
          ) : (
            <div className="grid gap-4">
              {upcomingMatches.map((m) => (
                <MatchCard key={m.id} match={m} />
              ))}
            </div>
          )}
        </section>

        <section className="space-y-4">
          <h2 className="text-lg font-display font-bold text-white">Completed Results</h2>
          {completedMatches.length === 0 ? (
            <div className="card-surface p-5 text-sm text-slate-500">No completed matches yet.</div>
          ) : (
            <div className="grid gap-4">
              {completedMatches.map((m) => (
                <MatchCard key={m.id} match={m} />
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
