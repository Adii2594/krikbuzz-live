import { Fragment, useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Trophy } from "lucide-react";
import { matchApi } from "../api/client";
import { useMatchWebSocket } from "../hooks/useMatchWebSocket";
import PredictionPanel from "../components/PredictionPanel";
import ChatPanel from "../components/ChatPanel";
import AskMatchPanel from "../components/AskMatchPanel";
import { MatchCentreSkeleton } from "../components/Skeletons";
import { useToast } from "../context/ToastContext";

export default function MatchCentrePage() {
  const { matchId = "demo" } = useParams();
  const { showToast } = useToast();

  const [match, setMatch] = useState(null);
  const [scoreboard, setScoreboard] = useState(null);
  const [balls, setBalls] = useState([]);
  const [chatMessages, setChatMessages] = useState([]);
  const [leaderboard, setLeaderboard] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [flashSeq, setFlashSeq] = useState(null);
  const [predRefresh, setPredRefresh] = useState(0);
  const [tab, setTab] = useState("Live Score");

  const loadAll = useCallback(async () => {
    try {
      const [detail, ballsRes, chatRes, lbRes] = await Promise.all([
        matchApi.detail(matchId),
        matchApi.balls(matchId, 0, 500),
        matchApi.chatList(matchId),
        matchApi.leaderboard(matchId),
      ]);
      setMatch(detail);
      setScoreboard(detail.scoreboard);
      setBalls(ballsRes.balls || []);
      setChatMessages(chatRes.messages || []);
      setLeaderboard(lbRes.entries || []);
      setError("");
    } catch (err) {
      setError(err.userMessage || "Failed to load match centre.");
    } finally {
      setLoading(false);
    }
  }, [matchId]);

  useEffect(() => {
    setLoading(true);
    loadAll();
  }, [loadAll]);

  const handleBall = useCallback((ballEvent) => {
    setBalls((prev) => {
      if (prev.some((b) => b.seq === ballEvent.seq)) return prev;
      return [...prev, ballEvent];
    });
    setFlashSeq(ballEvent.seq);
    // Refresh detailed batting/bowling card & open prediction over cleanly
    matchApi
      .detail(matchId)
      .then((detail) => {
        setMatch(detail);
        setScoreboard(detail.scoreboard);
      })
      .catch(() => {});
    setPredRefresh((n) => n + 1);
  }, [matchId]);

  const handleScoreboard = useCallback((event) => {
    if (event.scoreboard) {
      setScoreboard(event.scoreboard);
      setMatch((prev) =>
        prev
          ? {
              ...prev,
              status: event.match_status || prev.status,
              current_innings: event.current_innings || prev.current_innings,
            }
          : prev
      );
    }
  }, []);

  const handleCommentaryUpdate = useCallback((event) => {
    setBalls((prev) =>
      prev.map((b) =>
        b.seq === event.seq
          ? {
              ...b,
              commentary: event.commentary,
              commentary_source: event.commentary_source || "ai",
            }
          : b
      )
    );
  }, []);

  const handleChatMessage = useCallback((msg) => {
    setChatMessages((prev) => {
      if (prev.some((m) => m.id === msg.id)) return prev;
      return [...prev, msg];
    });
  }, []);

  const handleLeaderboardUpdate = useCallback(
    (event) => {
      if (event.leaderboard?.entries) {
        setLeaderboard(event.leaderboard.entries);
      }
      setPredRefresh((n) => n + 1);
      if (event.over_scored) {
        showToast(
          `Over ${event.over_scored.over_number} scored (${event.over_scored.total_runs} runs) — Leaderboard updated!`,
          "info"
        );
      }
    },
    [showToast]
  );

  const handleReset = useCallback(() => {
    showToast("Demo match reset — new innings starting!", "info");
    loadAll();
    setPredRefresh((n) => n + 1);
  }, [loadAll, showToast]);

  const { status: wsStatus, lastSeq } = useMatchWebSocket({
    matchId,
    initialSeq: match?.latest_seq || 0,
    onBall: handleBall,
    onScoreboard: handleScoreboard,
    onCommentaryUpdate: handleCommentaryUpdate,
    onChatMessage: handleChatMessage,
    onLeaderboardUpdate: handleLeaderboardUpdate,
    onReset: handleReset,
  });

  if (loading) {
    return <MatchCentreSkeleton />;
  }

  if (error || !match) {
    return (
      <div className="max-w-xl mx-auto my-12 card-surface p-8 text-center space-y-4">
        <h2 className="text-xl font-display font-bold text-rose-400">
          Match Not Found
        </h2>
        <p className="text-sm text-slate-400">{error || "Could not load match data."}</p>
        <Link to="/" className="btn-secondary inline-flex">
          <ArrowLeft className="h-4 w-4" />
          Back to Matches
        </Link>
      </div>
    );
  }

  const lastBall = balls.length > 0 ? balls[balls.length - 1] : match.last_ball;
  const inningsNo = scoreboard?.innings_number || match.current_innings;
  const current = balls.filter((b) => b.innings === inningsNo);
  const fours = current.filter((b) => b.runs === 4).length;
  const sixes = current.filter((b) => b.runs === 6).length;
  const scoreFor = (team) => (match.innings_scores || []).map((s) => (s.innings_number === inningsNo && scoreboard ? scoreboard : s))
    .find((s) => s.batting_team === team && (s.legal_balls > 0 || s.innings_number === inningsNo));
  const batters = match.batting_card || [];
  const bowlers = match.bowling_card || [];
  const commentary = (rows) => (
    <Card title="Ball-by-Ball Commentary">
      {rows.length === 0 && <p className="text-sm text-slate-400">Waiting for the first ball.</p>}
      <ul>
        {rows.map((b) => (
          <li key={b.seq} className="flex items-center gap-4 border-t border-blue-900/50 py-2 text-sm">
            <span className="w-10 font-bold tabular-nums">{b.over_number - 1}.{b.ball_number}</span>
            <span className={`grid h-7 w-7 shrink-0 place-items-center rounded-full font-bold ${b.wickets ? "bg-red-600" : b.runs >= 4 ? "bg-blue-600" : "bg-slate-700"}`}>
              {b.wickets ? "W" : b.runs + b.extras || "•"}
            </span>
            <span className="min-w-0 flex-1">{b.commentary}</span>
          </li>
        ))}
      </ul>
    </Card>
  );
  const newest = [...balls].reverse();
  const tables = (
    <div className="grid gap-3 md:grid-cols-5">
      <div className="md:col-span-3"><Card title={`${scoreboard?.batting_team || match.team_a} Innings`}>
        <Table head={["Batsman", "R (B)", "4s", "6s", "SR"]}
          rows={batters.filter((b) => tab === "Scorecard" || !b.is_out).map((b) => [`${b.name}${b.is_striker ? " *" : ""}`, `${b.runs} (${b.balls})`, b.fours, b.sixes, b.strike_rate])} />
      </Card></div>
      <div className="md:col-span-2"><Card title="Bowling">
        <Table head={["Bowler", "O", "R", "W"]} rows={bowlers.map((b) => [b.name, b.overs_display, b.runs_conceded, b.wickets])} />
      </Card></div>
    </div>
  );

  return (
    <div className="grid gap-3 xl:grid-cols-[minmax(0,1fr)_22rem]">
      <div className="space-y-3 min-w-0">
        <section aria-label="Live scoreboard" className="rounded-2xl border border-blue-700/60 bg-[radial-gradient(ellipse_at_top_left,#1d4ed8_0%,#0a1a45_45%,#050d26_100%)] p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
            <Link to="/" className="rounded-full border border-blue-500/50 px-3 py-1.5 inline-flex items-center gap-1.5"><ArrowLeft className="h-4 w-4" />Back to Home</Link>
            <span className="flex items-center gap-3">
              <span className="rounded-full bg-red-600 px-3 py-1 text-xs font-bold">{wsStatus === "live" ? (match.status === "live" ? "● LIVE" : match.status) : "Reconnecting…"}</span>
              <span className="inline-flex items-center gap-1.5"><Trophy className="h-4 w-4 text-amber-400" />{match.series_name || match.title}</span>
            </span>
          </div>
          <div className="mt-4 flex flex-wrap items-center justify-around gap-4 text-center">
            {[[match.team_a, match.team_a_short], [match.team_b, match.team_b_short]].map(([team, short], i) => {
              const s = scoreFor(team);
              return (
                <Fragment key={team}>
                  {i === 1 && <span className="text-4xl font-black italic text-sky-300">VS</span>}
                  <div>
                    <Flag code={short} />
                    <h2 className="mt-1 font-bold uppercase">{team}</h2>
                    <p className="text-4xl font-black tabular-nums">{s ? `${s.total_runs}/${s.total_wickets}` : "–"}</p>
                    <p className="text-sm text-slate-300">{s ? `(${s.overs_display} overs)` : "Yet to bat"}</p>
                  </div>
                </Fragment>
              );
            })}
            <div className="rounded-xl border border-blue-700/60 bg-blue-950/70 px-6 py-4">
              {scoreboard?.runs_needed != null ? (
                <><p className="font-bold">{scoreboard.batting_team} need</p>
                  <p className="text-3xl font-black text-cyan-300">{scoreboard.runs_needed} runs</p>
                  <p className="text-sm font-semibold">from {scoreboard.balls_remaining} balls</p></>
              ) : (
                <><p className="font-bold">{scoreboard?.batting_team} batting</p><p className="text-sm text-slate-300">{match.result_text || "First innings"}</p></>
              )}
              <p className="mt-2 rounded-full bg-blue-700 px-4 py-1 text-sm font-bold">Run Rate: {scoreboard?.run_rate ?? "–"}</p>
            </div>
          </div>
        </section>

        <div className="flex gap-1 overflow-x-auto rounded-full border border-blue-900 bg-blue-950/50 p-1" role="tablist">
          {["Live Score", "Ball-by-Ball", "Scorecard", "Match Stats", "Players"].map((t) => (
            <button key={t} role="tab" aria-selected={tab === t} onClick={() => setTab(t)}
              className={`whitespace-nowrap rounded-full px-4 py-2 text-sm font-semibold ${tab === t ? "bg-gradient-to-r from-blue-600 to-sky-500" : "text-slate-300"}`}>{t}</button>
          ))}
        </div>

        {tab === "Live Score" && <>{tables}{commentary(newest.slice(0, 4))}</>}
        {tab === "Ball-by-Ball" && commentary(newest.slice(0, 60))}
        {tab === "Scorecard" && tables}
        {tab === "Match Stats" && (
          <Card title="Match Stats">
            <Table head={["Measure", "This innings"]} rows={[["Fours", fours], ["Sixes", sixes], ["Extras", scoreboard?.extras_total ?? 0], ["Partnership", `${scoreboard?.partnership_runs ?? 0} (${scoreboard?.partnership_balls ?? 0})`]]} />
          </Card>
        )}
        {tab === "Players" && (
          <div className="grid grid-cols-2 gap-3">
            {[[match.team_a, match.team_a_players], [match.team_b, match.team_b_players]].map(([team, list]) => (
              <Card key={team} title={team}><ul className="text-sm space-y-1">{(list || []).map((p) => <li key={p}>{p}</li>)}</ul></Card>
            ))}
          </div>
        )}

        <Card title="Top Fans This Match">
          {leaderboard.length === 0 ? <p className="text-sm text-slate-400">No points yet. Make a prediction to appear here.</p> : (
            <ol className="grid gap-2 sm:grid-cols-3">
              {leaderboard.slice(0, 3).map((e) => (
                <li key={e.user_id} className="flex items-center gap-3">
                  <span className="grid h-10 w-10 place-items-center rounded-full bg-amber-500 font-black text-black">{e.rank}</span>
                  <span><b className="block text-sm">{e.user_name}</b><span className="text-cyan-300 font-bold">{e.total_points} pts</span></span>
                </li>
              ))}
            </ol>
          )}
        </Card>
      </div>

      <div className="space-y-3 min-w-0">
        <div className="relative h-44 overflow-hidden rounded-2xl border border-blue-700/60 bg-[radial-gradient(ellipse_at_center,#3f7d3a,#14401f)]">
          <div className="absolute left-1/2 top-6 h-32 w-16 -translate-x-1/2 bg-[#c9a873]" />
          <span className="absolute left-3 top-3 rounded bg-red-600 px-2 py-0.5 text-xs font-bold">● LIVE</span>
          <div className="absolute inset-x-0 bottom-0 bg-black/70 p-2 text-center text-sm">
            <b className="text-lg">{lastBall ? (lastBall.wickets ? "WICKET" : `${lastBall.runs + lastBall.extras} run(s)`) : "Waiting"}</b>
            {lastBall && <span className="block text-slate-300">{lastBall.bowler_name} to {lastBall.batter_name}</span>}
          </div>
        </div>
        <Card title="Live Match Stats">
          <div className="flex justify-around">
            <Gauge label="Run Rate" value={scoreboard?.run_rate} color="#0ea5e9" />
            <Gauge label="Required RR" value={scoreboard?.required_run_rate} color="#a855f7" />
          </div>
          <p className="mt-2 text-center text-sm text-slate-300">Fours <b>{fours}</b> | Sixes <b>{sixes}</b> | Overs <b>{scoreboard?.overs_display}</b></p>
        </Card>
        <div id="predictions"><PredictionPanel matchId={matchId} refreshTrigger={predRefresh} /></div>
        <div id="chat"><ChatPanel matchId={matchId} messages={chatMessages} onMessageSent={handleChatMessage} /></div>
        <div id="ask"><AskMatchPanel matchId={matchId} /></div>
      </div>
    </div>
  );
}

function Card({ title, children }) {
  return (
    <section className="h-full rounded-2xl border border-blue-900/70 bg-[#08163a] p-4">
      <h3 className="mb-2 font-bold">{title}</h3>
      {children}
    </section>
  );
}

function Table({ head, rows }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm tabular-nums">
        <thead className="text-slate-400"><tr>{head.map((h, i) => <th key={h} className={`py-1 font-medium ${i ? "text-right" : "text-left"}`}>{h}</th>)}</tr></thead>
        <tbody>{rows.map((r) => <tr key={r[0]} className="border-t border-blue-900/50">{r.map((c, i) => <td key={i} className={`py-1.5 ${i ? "text-right" : "text-left"}`}>{c}</td>)}</tr>)}</tbody>
      </table>
    </div>
  );
}

function Gauge({ label, value, color }) {
  const fill = Math.min((value || 0) / 18, 1) * 270;
  return (
    <div className="grid h-28 w-28 place-items-center rounded-full" style={{ background: `conic-gradient(from 225deg, ${color} ${fill}deg, #1e2e4d ${fill}deg 270deg, transparent 270deg)` }}>
      <div className="grid h-24 w-24 place-content-center rounded-full bg-[#08163a] text-center">
        <span className="text-xs">{label}</span><b className="text-xl">{value ?? "–"}</b>
      </div>
    </div>
  );
}

function Flag({ code }) {
  const styles = {
    IND: "linear-gradient(#f93 33%, #fff 33% 66%, #138808 66%)",
    AUS: "#012169",
  };
  return (
    <span className="mx-auto grid h-9 w-14 place-items-center rounded text-xs font-bold" style={{ background: styles[code] || "#1e3a8a" }}>
      {code === "IND" ? <span className="h-2.5 w-2.5 rounded-full border-2 border-blue-900" /> : code === "AUS" ? "✦ ✦" : code}
    </span>
  );
}
