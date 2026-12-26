import { useEffect, useState } from "react";
import { Award, Shield, Target, Trophy, User as UserIcon } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { formatDateTime } from "../utils/format";

export default function ProfilePage() {
  const { user, refreshProfile } = useAuth();
  const [profile, setProfile] = useState(user);

  useEffect(() => {
    refreshProfile().then((p) => {
      if (p) setProfile(p);
    });
  }, [refreshProfile]);

  const data = profile || user;
  if (!data) return null;

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="card-surface p-6 sm:p-8 flex flex-col sm:flex-row items-start sm:items-center gap-5">
        <div className="h-16 w-16 rounded-2xl bg-gradient-to-br from-pitch-400 to-emerald-600 flex items-center justify-center shrink-0">
          <UserIcon className="h-8 w-8 text-navy-950" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-display font-bold text-white">{data.name}</h1>
            <span
              className={`rounded-full px-2.5 py-0.5 text-xs font-bold uppercase ${
                data.role === "admin"
                  ? "bg-amber-500/20 text-amber-300 border border-amber-500/40"
                  : "bg-pitch-500/15 text-pitch-400 border border-pitch-500/30"
              }`}
            >
              {data.role}
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">{data.email}</p>
          {data.created_at && (
            <p className="text-xs text-slate-500 mt-1">
              Joined {formatDateTime(data.created_at)}
            </p>
          )}
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {[
          { icon: Trophy, label: "Total Points", value: data.total_points ?? 0, color: "text-pitch-400" },
          { icon: Target, label: "Predictions", value: data.total_predictions ?? 0, color: "text-sky-400" },
          { icon: Award, label: "Exact Hits", value: data.correct_predictions ?? 0, color: "text-amber-400" },
          { icon: Shield, label: "Matches", value: data.matches_participated ?? 0, color: "text-purple-400" },
        ].map(({ icon: Icon, label, value, color }) => (
          <div key={label} className="card-surface p-4 text-center space-y-1.5">
            <Icon className={`h-5 w-5 mx-auto ${color}`} />
            <p className="text-2xl font-display font-bold text-white tabular-nums">{value}</p>
            <p className="text-xs text-slate-400">{label}</p>
          </div>
        ))}
      </div>

      <div className="card-surface p-6">
        <h2 className="font-display font-bold text-base text-white">Prediction Accuracy</h2>
        <div className="mt-3 flex items-center gap-4">
          <div className="flex-1 h-3 rounded-full bg-navy-800 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-pitch-500 to-sky-400 rounded-full transition-all"
              style={{ width: `${Math.min(100, data.accuracy_pct ?? 0)}%` }}
            />
          </div>
          <span className="font-mono text-sm font-bold text-pitch-400 tabular-nums">
            {data.accuracy_pct ?? 0}%
          </span>
        </div>
        <p className="text-xs text-slate-400 mt-2">
          Based on {data.scored_predictions ?? 0} scored over prediction
          {data.scored_predictions === 1 ? "" : "s"}.
        </p>
      </div>
    </div>
  );
}
