import { useState } from "react";
import { Sparkles, Send, Database } from "lucide-react";
import { matchApi } from "../api/client";

const SUGGESTED_QUESTIONS = [
  "Who is the top scorer?",
  "How many wickets have fallen?",
  "What is the current run rate?",
  "Who is batting right now?",
  "How many runs in the last over?",
  "How many balls have been bowled?",
];

export default function AskMatchPanel({ matchId }) {
  const [question, setQuestion] = useState("");
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const ask = async (qText) => {
    const q = (qText ?? question).trim();
    if (q.length < 2) return;
    setLoading(true);
    setError("");
    try {
      const data = await matchApi.askMatch(matchId, q);
      setHistory((prev) => [
        {
          id: `${Date.now()}`,
          question: data.question,
          answer: data.answer,
          source: data.source,
        },
        ...prev,
      ]);
      setQuestion("");
    } catch (err) {
      setError(err.userMessage || "Could not answer that question.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card-surface p-5 space-y-4">
      <div>
        <h2 className="font-display font-bold text-base text-white flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-pitch-400" />
          Ask the Match
        </h2>
        <p className="text-xs text-slate-400 mt-0.5 flex items-center gap-1">
          <Database className="h-3 w-3 text-sky-400" />
          Grounded exclusively in verified stored match records
        </p>
      </div>

      {/* Quick Prompts */}
      <div className="flex flex-wrap gap-1.5">
        {SUGGESTED_QUESTIONS.map((q) => (
          <button
            key={q}
            type="button"
            onClick={() => ask(q)}
            disabled={loading}
            className="rounded-lg border border-navy-700 bg-navy-950/60 px-2.5 py-1 text-[11px] text-slate-300 hover:border-pitch-500/50 hover:text-pitch-400 transition disabled:opacity-50"
          >
            {q}
          </button>
        ))}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          ask();
        }}
        className="flex gap-2"
      >
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask about score, wickets, batters, overs…"
          className="input-field !py-2"
          aria-label="Ask the match question"
        />
        <button
          type="submit"
          disabled={loading || question.trim().length < 2}
          className="btn-primary !px-3.5 !py-2 shrink-0"
          aria-label="Submit question"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>

      {error && (
        <p role="alert" className="text-xs text-rose-400 bg-rose-500/10 border border-rose-500/30 rounded-lg px-3 py-2">
          {error}
        </p>
      )}

      {loading && (
        <div className="rounded-xl border border-navy-800 bg-navy-950/60 p-3 text-xs text-slate-400 animate-pulse">
          Querying verified match facts…
        </div>
      )}

      {history.length > 0 && (
        <div className="space-y-3 max-h-64 overflow-y-auto pr-1">
          {history.map((item) => (
            <div
              key={item.id}
              className="rounded-xl border border-navy-800 bg-navy-950/70 p-3.5 space-y-1.5 animate-slide-in"
            >
              <p className="text-xs font-semibold text-sky-300">Q: {item.question}</p>
              <p className="text-sm text-slate-100 leading-relaxed">{item.answer}</p>
              <p className="text-[10px] text-slate-500 uppercase tracking-wider">
                Source: {item.source === "ai" ? "AI grounded answer" : "Verified match engine"}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
