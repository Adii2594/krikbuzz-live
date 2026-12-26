import { Radio, ShieldCheck, Users } from "lucide-react";
import TeamBadge from "./TeamBadge";
import { ballBadgeClass, formatBallBadge } from "../utils/format";

export default function Scoreboard({
  match,
  scoreboard,
  lastBall,
  recentOvers = [],
  wsStatus = "live",
  flashSeq = null,
}) {
  if (!match) return null;

  const isLive = match.status === "live";
  const battingTeam = scoreboard?.batting_team || match.team_a;
  const bowlingTeam = scoreboard?.bowling_team || match.team_b;
  const battingShort =
    battingTeam === match.team_a ? match.team_a_short : match.team_b_short;
  const bowlingShort =
    bowlingTeam === match.team_a ? match.team_a_short : match.team_b_short;

  const wsBadge =
    wsStatus === "live"
      ? { label: "WS Live", cls: "text-pitch-400 bg-pitch-500/10 border-pitch-500/30" }
      : wsStatus === "reconnecting"
      ? { label: "Reconnecting…", cls: "text-amber-300 bg-amber-500/10 border-amber-500/30" }
      : { label: "Connecting…", cls: "text-slate-300 bg-navy-800 border-navy-600" };

  return (
    <section
      className="card-surface overflow-hidden relative"
      aria-label="Live scoreboard"
    >
      <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-pitch-500 via-sky-400 to-pitch-500" />

      <div className="p-5 sm:p-6 space-y-5">
        {/* Header Meta */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              {isLive ? (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-rose-500/20 border border-rose-500/40 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider text-rose-400">
                  <span className="h-2 w-2 rounded-full bg-rose-500 animate-pulse-live" />
                  Live
                </span>
              ) : (
                <span className="rounded-full bg-navy-800 border border-navy-600 px-2.5 py-0.5 text-[11px] font-semibold uppercase text-slate-300">
                  {match.status}
                </span>
              )}
              <span className="text-xs font-medium text-slate-400">
                Innings {scoreboard?.innings_number || match.current_innings} •{" "}
                {match.format} ({match.overs_limit} ov)
              </span>
            </div>
            <h1 className="text-lg sm:text-xl font-display font-bold text-white mt-1.5">
              {match.title}
            </h1>
            {match.venue && (
              <p className="text-xs text-slate-400 mt-0.5">{match.venue}</p>
            )}
          </div>

          <div
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${wsBadge.cls}`}
          >
            <Radio className="h-3.5 w-3.5" />
            {wsBadge.label}
          </div>
        </div>

        {/* Main Score Row */}
        <div
          key={flashSeq || "static"}
          className={`flex flex-col md:flex-row md:items-center justify-between gap-5 rounded-2xl border border-navy-700/70 bg-navy-950/60 p-4 sm:p-5 ${
            flashSeq ? "animate-flash-run" : ""
          }`}
        >
          <div className="flex items-center gap-4">
            <TeamBadge shortCode={battingShort} size="lg" />
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Batting • vs {bowlingTeam} ({bowlingShort})
              </p>
              <div className="flex items-baseline gap-3 mt-0.5">
                <span
                  data-testid="scoreboard-score"
                  className="text-4xl sm:text-5xl font-display font-bold text-white tabular-nums tracking-tight"
                >
                  {scoreboard?.total_runs ?? 0}/{scoreboard?.total_wickets ?? 0}
                </span>
                <span
                  data-testid="scoreboard-overs"
                  className="text-lg font-mono font-semibold text-pitch-400 tabular-nums"
                >
                  ({scoreboard?.overs_display ?? "0.0"} ov)
                </span>
              </div>
              {match.result_text ? (
                <p className="text-sm font-semibold text-pitch-400 mt-1">
                  {match.result_text}
                </p>
              ) : scoreboard?.target ? (
                <p className="text-xs text-amber-300 font-medium mt-1">
                  Target {scoreboard.target} • Need {scoreboard.runs_needed} runs
                  in {scoreboard.balls_remaining} balls
                </p>
              ) : (
                match.toss_info && (
                  <p className="text-xs text-slate-400 mt-1">{match.toss_info}</p>
                )
              )}
            </div>
          </div>

          {/* Metrics Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-2 lg:grid-cols-4 gap-3 shrink-0">
            <div className="rounded-xl bg-navy-900/90 border border-navy-700/60 px-3.5 py-2.5 text-center">
              <p className="text-[10px] uppercase tracking-wider text-slate-400">CRR</p>
              <p
                data-testid="scoreboard-crr"
                className="font-mono text-base font-bold text-white tabular-nums mt-0.5"
              >
                {Number(scoreboard?.run_rate ?? 0).toFixed(2)}
              </p>
            </div>
            <div className="rounded-xl bg-navy-900/90 border border-navy-700/60 px-3.5 py-2.5 text-center">
              <p className="text-[10px] uppercase tracking-wider text-slate-400">
                {scoreboard?.required_run_rate !== null &&
                scoreboard?.required_run_rate !== undefined
                  ? "RRR"
                  : "Extras"}
              </p>
              <p className="font-mono text-base font-bold text-sky-300 tabular-nums mt-0.5">
                {scoreboard?.required_run_rate !== null &&
                scoreboard?.required_run_rate !== undefined
                  ? Number(scoreboard.required_run_rate).toFixed(2)
                  : scoreboard?.extras_total ?? 0}
              </p>
            </div>
            <div className="rounded-xl bg-navy-900/90 border border-navy-700/60 px-3.5 py-2.5 text-center">
              <p className="text-[10px] uppercase tracking-wider text-slate-400">
                Partnership
              </p>
              <p className="font-mono text-base font-bold text-pitch-400 tabular-nums mt-0.5">
                {scoreboard?.partnership_runs ?? 0}
                <span className="text-xs text-slate-400 font-normal">
                  ({scoreboard?.partnership_balls ?? 0})
                </span>
              </p>
            </div>
            <div className="rounded-xl bg-navy-900/90 border border-navy-700/60 px-3.5 py-2.5 text-center">
              <p className="text-[10px] uppercase tracking-wider text-slate-400">
                Last Ball
              </p>
              <div className="mt-0.5 flex justify-center">
                {lastBall ? (
                  <span
                    className={`inline-flex items-center justify-center rounded-md border px-2 py-0.5 text-xs font-mono font-bold ${ballBadgeClass(
                      formatBallBadge(lastBall)
                    )}`}
                  >
                    {formatBallBadge(lastBall)}
                  </span>
                ) : (
                  <span className="text-sm text-slate-500">—</span>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Crease & Bowling + Recent Overs */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="rounded-xl border border-navy-800 bg-navy-950/40 p-3.5 flex flex-wrap items-center justify-between gap-3 text-sm">
            <div className="flex items-center gap-2.5">
              <Users className="h-4 w-4 text-pitch-400 shrink-0" />
              <div>
                <p className="text-[10px] uppercase tracking-wider text-slate-500">
                  At the crease
                </p>
                <p className="font-medium text-slate-100">
                  {scoreboard?.striker_name || "TBD"}
                  <span className="text-pitch-400 font-bold ml-0.5">*</span>
                  <span className="mx-2 text-navy-600">|</span>
                  <span className="text-slate-300">
                    {scoreboard?.non_striker_name || "TBD"}
                  </span>
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="h-4 w-4 text-sky-400 shrink-0" />
              <div className="text-right sm:text-left">
                <p className="text-[10px] uppercase tracking-wider text-slate-500">
                  Bowling
                </p>
                <p className="font-medium text-slate-100">
                  {scoreboard?.current_bowler || "TBD"}
                </p>
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-navy-800 bg-navy-950/40 p-3.5">
            <p className="text-[10px] uppercase tracking-wider text-slate-500 mb-2">
              Recent Overs
            </p>
            {recentOvers.length === 0 ? (
              <p className="text-xs text-slate-500">No deliveries bowled yet.</p>
            ) : (
              <div className="flex items-center gap-3 overflow-x-auto pb-1">
                {recentOvers.slice(0, 4).map((ov) => (
                  <div
                    key={`${ov.innings}-${ov.over_number}`}
                    className="flex items-center gap-1.5 shrink-0 pr-3 border-r border-navy-800 last:border-0"
                  >
                    <span className="text-[11px] font-mono text-slate-400 mr-0.5">
                      Ov {ov.over_number}:
                    </span>
                    {ov.balls.map((b, i) => (
                      <span
                        key={i}
                        className={`h-6 min-w-[24px] px-1 inline-flex items-center justify-center rounded-md border text-[10px] font-mono font-bold ${ballBadgeClass(
                          b
                        )}`}
                      >
                        {b}
                      </span>
                    ))}
                    <span className="text-[10px] font-semibold text-pitch-400 ml-1">
                      ({ov.runs})
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
