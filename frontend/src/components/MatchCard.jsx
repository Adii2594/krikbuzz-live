import { Link } from "react-router-dom";
import { Calendar, MapPin, ArrowRight } from "lucide-react";
import TeamBadge from "./TeamBadge";
import { formatDateTime } from "../utils/format";

export default function MatchCard({ match }) {
  const isLive = match.status === "live";
  const isCompleted = match.status === "completed";

  const inn1 = match.innings_scores?.find((i) => i.innings_number === 1);
  const inn2 = match.innings_scores?.find((i) => i.innings_number === 2);

  const scoreForTeam = (teamName) => {
    const found = [inn1, inn2].find(
      (i) => i && i.batting_team === teamName && i.status !== "not_started"
    );
    if (!found) return null;
    return `${found.total_runs}/${found.total_wickets} (${found.overs_display})`;
  };

  const scoreA = scoreForTeam(match.team_a);
  const scoreB = scoreForTeam(match.team_b);

  return (
    <Link
      to={`/matches/${match.id}`}
      className="card-surface p-5 flex flex-col justify-between gap-4 hover:border-pitch-500/50 hover:-translate-y-0.5 transition group"
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
            {match.series_name || match.format} • {match.format}
          </p>
          <h3 className="text-sm font-semibold text-slate-200 mt-0.5 line-clamp-1">
            {match.title}
          </h3>
        </div>
        {isLive ? (
          <span className="shrink-0 inline-flex items-center gap-1.5 rounded-full bg-rose-500/15 border border-rose-500/40 px-2.5 py-0.5 text-[11px] font-bold uppercase text-rose-400">
            <span className="h-1.5 w-1.5 rounded-full bg-rose-500 animate-pulse-live" />
            Live
          </span>
        ) : isCompleted ? (
          <span className="shrink-0 rounded-full bg-pitch-500/15 border border-pitch-500/40 px-2.5 py-0.5 text-[11px] font-semibold uppercase text-pitch-400">
            Completed
          </span>
        ) : (
          <span className="shrink-0 rounded-full bg-sky-500/15 border border-sky-500/40 px-2.5 py-0.5 text-[11px] font-semibold uppercase text-sky-300">
            Upcoming
          </span>
        )}
      </div>

      <div className="space-y-3">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <TeamBadge shortCode={match.team_a_short} size="sm" />
            <span className="font-semibold text-white truncate">{match.team_a}</span>
          </div>
          <span className="font-mono text-sm font-bold text-slate-100 tabular-nums shrink-0">
            {scoreA || "—"}
          </span>
        </div>

        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <TeamBadge shortCode={match.team_b_short} size="sm" />
            <span className="font-semibold text-white truncate">{match.team_b}</span>
          </div>
          <span className="font-mono text-sm font-bold text-slate-100 tabular-nums shrink-0">
            {scoreB || "—"}
          </span>
        </div>
      </div>

      <div className="pt-3 border-t border-navy-800/80 flex items-center justify-between gap-2 text-xs text-slate-400">
        <div className="truncate flex items-center gap-1.5">
          {match.result_text ? (
            <span className="text-pitch-400 font-medium truncate">{match.result_text}</span>
          ) : isLive && match.toss_info ? (
            <span className="truncate">{match.toss_info}</span>
          ) : match.start_time ? (
            <>
              <Calendar className="h-3.5 w-3.5 shrink-0" />
              <span>{formatDateTime(match.start_time)}</span>
            </>
          ) : (
            <>
              <MapPin className="h-3.5 w-3.5 shrink-0" />
              <span className="truncate">{match.venue || "TBD"}</span>
            </>
          )}
        </div>
        <ArrowRight className="h-4 w-4 text-slate-500 group-hover:text-pitch-400 group-hover:translate-x-0.5 transition shrink-0" />
      </div>
    </Link>
  );
}
