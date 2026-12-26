import { useEffect, useRef, useState } from "react";
import { getWsBaseUrl } from "../api/client";

/**
 * Manages a resilient match WebSocket connection with:
 * - Tracking of last successfully processed `seq`
 * - Automatic reconnect sending `since={lastSeq}` for missed-ball replay
 * - Heartbeat ping/pong
 */
export function useMatchWebSocket({
  matchId,
  initialSeq = 0,
  onBall,
  onScoreboard,
  onCommentaryUpdate,
  onChatMessage,
  onLeaderboardUpdate,
  onReset,
}) {
  const [status, setStatus] = useState("connecting"); // connecting | live | reconnecting | offline
  const [lastSeq, setLastSeq] = useState(initialSeq);
  const lastSeqRef = useRef(initialSeq);

  const callbacksRef = useRef({
    onBall,
    onScoreboard,
    onCommentaryUpdate,
    onChatMessage,
    onLeaderboardUpdate,
    onReset,
  });

  useEffect(() => {
    callbacksRef.current = {
      onBall,
      onScoreboard,
      onCommentaryUpdate,
      onChatMessage,
      onLeaderboardUpdate,
      onReset,
    };
  });

  useEffect(() => {
    if (initialSeq > lastSeqRef.current) {
      lastSeqRef.current = initialSeq;
      setLastSeq(initialSeq);
    }
  }, [initialSeq]);

  useEffect(() => {
    if (!matchId) return undefined;

    let ws = null;
    let reconnectTimer = null;
    let pingTimer = null;
    let attempt = 0;
    let disposed = false;

    const connect = () => {
      if (disposed) return;
      const since = lastSeqRef.current || 0;
      const url = `${getWsBaseUrl()}?matchId=${encodeURIComponent(matchId)}&since=${since}`;
      setStatus(attempt === 0 ? "connecting" : "reconnecting");

      try {
        ws = new WebSocket(url);
      } catch {
        scheduleReconnect();
        return;
      }

      ws.onopen = () => {
        attempt = 0;
        setStatus("live");
        pingTimer = setInterval(() => {
          if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: "ping" }));
          }
        }, 20000);
      };

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          const cb = callbacksRef.current;

          if (msg.type === "ping") {
            ws?.send(JSON.stringify({ type: "pong" }));
            return;
          }
          if (msg.type === "pong") return;

          if (msg.type === "ready") {
            setStatus("live");
            if (typeof msg.last_seq === "number" && msg.last_seq > lastSeqRef.current) {
              lastSeqRef.current = msg.last_seq;
              setLastSeq(msg.last_seq);
            }
            return;
          }

          if (msg.type === "ball") {
            if (typeof msg.seq === "number" && msg.seq <= lastSeqRef.current) {
              return; // deduplicate
            }
            lastSeqRef.current = msg.seq;
            setLastSeq(msg.seq);
            cb.onBall?.(msg);
            return;
          }

          if (msg.type === "scoreboard") {
            cb.onScoreboard?.(msg);
            return;
          }
          if (msg.type === "commentary_update") {
            cb.onCommentaryUpdate?.(msg);
            return;
          }
          if (msg.type === "chat") {
            cb.onChatMessage?.(msg);
            return;
          }
          if (msg.type === "leaderboard_update") {
            cb.onLeaderboardUpdate?.(msg);
            return;
          }
          if (msg.type === "match_reset") {
            lastSeqRef.current = 0;
            setLastSeq(0);
            cb.onReset?.(msg);
          }
        } catch {
          // Ignore malformed frame safely
        }
      };

      ws.onerror = () => {
        ws?.close();
      };

      ws.onclose = () => {
        if (pingTimer) {
          clearInterval(pingTimer);
          pingTimer = null;
        }
        if (!disposed) {
          scheduleReconnect();
        }
      };
    };

    const scheduleReconnect = () => {
      if (disposed) return;
      attempt += 1;
      const delay = Math.min(8000, 600 * Math.pow(1.6, Math.min(attempt, 6)));
      setStatus("reconnecting");
      reconnectTimer = setTimeout(connect, delay);
    };

    connect();

    return () => {
      disposed = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      if (pingTimer) clearInterval(pingTimer);
      if (ws) {
        ws.onclose = null;
        ws.close();
      }
    };
  }, [matchId]);

  return { status, lastSeq };
}
