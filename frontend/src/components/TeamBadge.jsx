import { teamColorGradient } from "../utils/format";

export default function TeamBadge({ shortCode, size = "md" }) {
  const dims =
    size === "lg"
      ? "h-12 w-12 text-sm rounded-2xl"
      : size === "sm"
      ? "h-7 w-7 text-[10px] rounded-lg"
      : "h-9 w-9 text-xs rounded-xl";

  return (
    <div
      className={`shrink-0 flex items-center justify-center font-display font-bold text-white shadow-inner bg-gradient-to-br ${teamColorGradient(
        shortCode
      )} ${dims}`}
      aria-hidden="true"
    >
      {(shortCode || "TM").slice(0, 3).toUpperCase()}
    </div>
  );
}
