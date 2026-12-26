export function formatBallBadge(ball) {
  if (!ball) return "";
  if (ball.wickets > 0) return ball.runs > 0 ? `${ball.runs}+W` : "W";
  if (ball.extra_type === "wide") return ball.extras > 1 ? `${ball.extras}WD` : "WD";
  if (ball.extra_type === "no_ball") return ball.runs > 0 ? `${ball.runs}+NB` : "NB";
  if (ball.extra_type === "bye") return `${ball.extras}B`;
  if (ball.extra_type === "leg_bye") return `${ball.extras}LB`;
  return String(ball.runs ?? 0);
}

export function ballBadgeClass(badge) {
  const b = String(badge || "").toUpperCase();
  if (b.includes("W") && b !== "WD" && !b.endsWith("WD")) {
    return "bg-rose-500 text-white border-rose-400";
  }
  if (b === "6" || b.startsWith("6+")) {
    return "bg-pitch-500 text-navy-950 border-pitch-400";
  }
  if (b === "4" || b.startsWith("4+")) {
    return "bg-sky-500 text-navy-950 border-sky-400";
  }
  if (b.includes("WD") || b.includes("NB")) {
    return "bg-amber-500/20 text-amber-300 border-amber-500/50";
  }
  if (b === "0") {
    return "bg-navy-800 text-slate-400 border-navy-600";
  }
  return "bg-navy-700 text-slate-100 border-navy-600";
}

export function formatOverBall(overNumber, ballNumber) {
  const displayOver = Math.max(0, Number(overNumber || 1) - 1);
  return `${displayOver}.${ballNumber ?? 0}`;
}

export function formatTime(isoString) {
  if (!isoString) return "";
  try {
    return new Date(isoString).toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}

export function formatDateTime(isoString) {
  if (!isoString) return "";
  try {
    return new Date(isoString).toLocaleString([], {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}

export function teamColorGradient(shortCode) {
  const code = String(shortCode || "").toUpperCase();
  const map = {
    IND: "from-blue-500 to-sky-400",
    AUS: "from-amber-400 to-yellow-500",
    ENG: "from-rose-500 to-red-600",
    SA: "from-emerald-500 to-green-600",
    NZ: "from-slate-600 to-slate-800",
    PAK: "from-emerald-600 to-teal-500",
  };
  return map[code] || "from-pitch-500 to-teal-500";
}
