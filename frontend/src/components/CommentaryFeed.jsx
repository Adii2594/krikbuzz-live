import { useEffect, useRef, useState } from "react";
import { Pause, Play, Sparkles } from "lucide-react";
import {
  ballBadgeClass,
  formatBallBadge,
  formatOverBall,
  formatTime,
} from "../utils/format";

export default function CommentaryFeed({ balls = [], loading = false }) {
  const [autoScroll, setAutoScroll] = useState(true);
  const topRef = useRef(null);

  // Balls are passed ascending or descending; show newest first for live sports feed UX
  const ordered = [...balls].sort((a, b) => b.seq - a.seq);

  useEffect(() => {
    if (autoScroll && topRef.current) {
      topRef.current.scrollTop = 0;
    }
  }, [balls.length, autoScroll]);

  return (
    <div className="card-surface flex flex-col h-full min-h-[420px]">
      <div className="px-5 py-3.5 border-b border-navy-800 flex items-center justify-between gap-2">
        <div>
          <h2 className="font-display font-bold text-base text-white">
            Ball-by-Ball Commentary
          </h2>
          <p className="text-xs text-slate-400">
            {balls.length} deliveries recorded • newest first
          </p>
        </div>
        <button
          onClick={() => setAutoScroll((s) => !s)}
          className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition ${
            autoScroll
              ? "border-pitch-500/40 bg-pitch-500/10 text-pitch-400"
              : "border-navy-700 bg-navy-800 text-slate-400"
          }`}
          aria-pressed={autoScroll}
        >
          {autoScroll ? <Play className="h-3 w-3" /> : <Pause className="h-3 w-3" />}
          Auto-scroll {autoScroll ? "On" : "Off"}
        </button>
      </div>

      <div
        ref={topRef}
        className="flex-1 overflow-y-auto divide-y divide-navy-800/70 max-h-[540px]"
        role="log"
        aria-live="polite"
      >
        {loading ? (
          <div className="p-5 space-y-4">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="h-14 bg-navy-800/60 rounded-xl animate-pulse" />
            ))}
          </div>
        ) : ordered.length === 0 ? (
          <div className="p-10 text-center text-sm text-slate-500">
            Waiting for the first delivery… Commentary will appear here live.
          </div>
        ) : (
          ordered.map((ball, idx) => {
            const badge = formatBallBadge(ball);
            return (
              <article
                key={`${ball.match_id}-${ball.seq}`}
                className={`px-5 py-3.5 flex items-start gap-3.5 hover:bg-navy-800/30 transition ${
                  idx === 0 ? "animate-slide-in bg-navy-850/40" : ""
                }`}
              >
                <div className="flex flex-col items-center gap-1 shrink-0 w-12 pt-0.5">
                  <span className="font-mono text-xs font-bold text-slate-300 tabular-nums">
                    {formatOverBall(ball.over_number, ball.ball_number)}
                  </span>
                  <span
                    className={`h-7 min-w-[30px] px-1.5 inline-flex items-center justify-center rounded-lg border text-xs font-mono font-bold ${ballBadgeClass(
                      badge
                    )}`}
                  >
                    {badge}
                  </span>
                </div>

                <div className="flex-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-400">
                    <span className="font-mono text-slate-500">#{ball.seq}</span>
                    <span>Inn {ball.innings}</span>
                    {ball.bowler_name && ball.batter_name && (
                      <span className="text-slate-300 font-medium">
                        {ball.bowler_name} to {ball.batter_name}
                      </span>
                    )}
                    {ball.commentary_source === "ai" && (
                      <span className="inline-flex items-center gap-1 rounded bg-purple-500/15 border border-purple-500/30 px-1.5 py-0.5 text-[10px] font-semibold text-purple-300">
                        <Sparkles className="h-2.5 w-2.5" />
                        AI
                      </span>
                    )}
                    <span className="ml-auto text-slate-500">
                      {formatTime(ball.created_at)}
                    </span>
                  </div>
                  <p className="text-sm text-slate-100 mt-1 leading-relaxed">
                    {ball.commentary}
                  </p>
                </div>
              </article>
            );
          })
        )}
      </div>
    </div>
  );
}
