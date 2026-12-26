import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { MessageSquare, Send, ShieldAlert } from "lucide-react";
import { matchApi } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { formatTime } from "../utils/format";

export default function ChatPanel({ matchId, messages = [], onMessageSent, loading = false }) {
  const { isAuthenticated } = useAuth();
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [rateLimited, setRateLimited] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length]);

  const handleSend = async (e) => {
    e.preventDefault();
    const trimmed = text.trim();
    if (!trimmed) return;
    setSending(true);
    setError("");
    setRateLimited(false);
    try {
      const msg = await matchApi.sendChat(matchId, trimmed);
      setText("");
      onMessageSent?.(msg);
    } catch (err) {
      if (err.response?.status === 429) {
        setRateLimited(true);
      }
      setError(err.userMessage || "Could not send message.");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="card-surface flex flex-col h-[460px]">
      <div className="px-5 py-3.5 border-b border-navy-800 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <MessageSquare className="h-4 w-4 text-pitch-400" />
          <h2 className="font-display font-bold text-base text-white">Fan Chat</h2>
        </div>
        <span className="text-[11px] text-slate-400">
          AI Moderated • 5 msgs / 10s
        </span>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-2.5">
        {loading ? (
          <div className="space-y-2">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-12 bg-navy-800/60 rounded-xl animate-pulse" />
            ))}
          </div>
        ) : messages.length === 0 ? (
          <div className="h-full flex items-center justify-center text-sm text-slate-500 text-center px-4">
            Be the first fan to drop a reaction for this match!
          </div>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className="rounded-xl border border-navy-800/80 bg-navy-950/60 px-3.5 py-2.5 animate-slide-in"
            >
              <div className="flex items-center gap-2 text-xs">
                <span className="font-semibold text-slate-100">{msg.user_name}</span>
                {msg.user_role === "admin" && (
                  <span className="rounded bg-amber-500/20 px-1.5 py-0.5 text-[9px] font-bold uppercase text-amber-300">
                    Admin
                  </span>
                )}
                <span className="ml-auto text-[10px] text-slate-500">
                  {formatTime(msg.created_at)}
                </span>
              </div>
              <p className="text-sm text-slate-300 mt-1 break-words">{msg.text}</p>
            </div>
          ))
        )}
        <div ref={bottomRef} />
      </div>

      <div className="p-3 border-t border-navy-800 space-y-2">
        {error && (
          <div
            role="alert"
            className={`flex items-start gap-2 rounded-lg border px-3 py-2 text-xs ${
              rateLimited
                ? "border-amber-500/40 bg-amber-500/10 text-amber-300"
                : "border-rose-500/40 bg-rose-500/10 text-rose-300"
            }`}
          >
            <ShieldAlert className="h-3.5 w-3.5 mt-0.5 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {isAuthenticated ? (
          <form onSubmit={handleSend} className="flex gap-2">
            <input
              type="text"
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="React to the match…"
              maxLength={500}
              className="input-field !py-2"
              aria-label="Chat message"
            />
            <button
              type="submit"
              disabled={sending || !text.trim()}
              className="btn-primary !px-3.5 !py-2 shrink-0"
              aria-label="Send message"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        ) : (
          <div className="flex items-center justify-between text-xs text-slate-400 px-1">
            <span>Sign in to join the live fan chat.</span>
            <Link to="/login" className="text-pitch-400 font-semibold hover:underline">
              Log in →
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}
