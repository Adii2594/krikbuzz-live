import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  Play,
  RotateCcw,
  Shield,
  Square,
  StepForward,
  Users,
  Wifi,
} from "lucide-react";
import { adminApi, matchApi } from "../api/client";
import { useToast } from "../context/ToastContext";

export default function AdminDashboardPage() {
  const { showToast } = useToast();
  const [overview, setOverview] = useState(null);
  const [matches, setMatches] = useState([]);
  const [users, setUsers] = useState([]);
  const [simStatuses, setSimStatuses] = useState({});
  const [loading, setLoading] = useState(true);
  const [busyMatch, setBusyMatch] = useState(null);
  const [intervalSec, setIntervalSec] = useState(2.5);

  const loadDashboard = useCallback(async () => {
    try {
      const [ov, ms, us] = await Promise.all([
        adminApi.overview(),
        matchApi.list(),
        adminApi.users(),
      ]);
      setOverview(ov);
      setMatches(ms);
      setUsers(us);

      const statusEntries = await Promise.all(
        ms.map(async (m) => {
          try {
            const st = await adminApi.simStatus(m.id);
            return [m.id, st];
          } catch {
            return [m.id, null];
          }
        })
      );
      setSimStatuses(Object.fromEntries(statusEntries));
    } catch (err) {
      showToast(err.userMessage || "Failed to load admin dashboard", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const handleSimAction = async (matchId, action) => {
    setBusyMatch(`${matchId}-${action}`);
    try {
      const payload =
        action === "start"
          ? { action, interval_seconds: Number(intervalSec) || 2.5 }
          : { action };
      const res = await adminApi.simControl(matchId, payload);
      showToast(`${matchId}: ${res.message}`, "success");
      await loadDashboard();
    } catch (err) {
      showToast(err.userMessage || "Simulator command failed", "error");
    } finally {
      setBusyMatch(null);
    }
  };

  const handleRoleToggle = async (targetUser) => {
    const nextRole = targetUser.role === "admin" ? "fan" : "admin";
    try {
      await adminApi.updateRole(targetUser.id, nextRole);
      showToast(`Updated ${targetUser.name} to ${nextRole}`, "success");
      await loadDashboard();
    } catch (err) {
      showToast(err.userMessage || "Could not update role", "error");
    }
  };

  if (loading) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="h-28 card-surface" />
        <div className="h-64 card-surface" />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-display font-bold text-white flex items-center gap-2.5">
            <Shield className="h-6 w-6 text-amber-400" />
            Admin Control Centre
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Manage matches, control live ball simulators, monitor WebSockets, and manage user roles.
          </p>
        </div>

        <div className="flex items-center gap-2 text-xs text-slate-300">
          <label htmlFor="sim-interval">Ball interval (s):</label>
          <input
            id="sim-interval"
            type="number"
            min="0.5"
            max="15"
            step="0.5"
            value={intervalSec}
            onChange={(e) => setIntervalSec(e.target.value)}
            className="input-field !w-20 !py-1.5"
          />
        </div>
      </div>

      {/* Overview Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Total Matches", value: overview?.total_matches ?? 0, icon: Activity, color: "text-pitch-400" },
          { label: "Live Matches", value: overview?.live_matches ?? 0, icon: Play, color: "text-rose-400" },
          { label: "Registered Users", value: overview?.total_users ?? 0, icon: Users, color: "text-sky-400" },
          { label: "Active WS Clients", value: overview?.active_ws_connections ?? 0, icon: Wifi, color: "text-amber-400" },
        ].map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="card-surface p-5 flex items-center justify-between">
            <div>
              <p className="text-xs text-slate-400">{label}</p>
              <p className="text-3xl font-display font-bold text-white tabular-nums mt-1">
                {value}
              </p>
            </div>
            <Icon className={`h-7 w-7 ${color} opacity-80`} />
          </div>
        ))}
      </div>

      {/* Matches & Simulator Management */}
      <section className="card-surface overflow-hidden">
        <div className="px-5 py-4 border-b border-navy-800">
          <h2 className="font-display font-bold text-base text-white">
            Match & Simulator Management
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-[11px] uppercase tracking-wider text-slate-400 border-b border-navy-800 bg-navy-950/40">
                <th className="py-3 px-4 text-left">Match</th>
                <th className="py-3 px-3 text-left">Score</th>
                <th className="py-3 px-3 text-left">Simulator</th>
                <th className="py-3 px-4 text-right">Controls</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800/60">
              {matches.map((m) => {
                const st = simStatuses[m.id];
                const running = st?.running ?? m.simulator_running;
                return (
                  <tr key={m.id} className="hover:bg-navy-800/20">
                    <td className="py-3 px-4">
                      <Link to={`/matches/${m.id}`} className="font-semibold text-white hover:text-pitch-400">
                        {m.title}
                      </Link>
                      <p className="text-[11px] font-mono text-slate-500">
                        id: {m.id} • seq: #{st?.latest_seq ?? m.latest_seq} • status: {m.status}
                      </p>
                    </td>
                    <td className="py-3 px-3 font-mono text-slate-200 tabular-nums">
                      {st ? `${st.score_display} (${st.overs_display})` : "—"}
                    </td>
                    <td className="py-3 px-3">
                      {running ? (
                        <span className="inline-flex items-center gap-1.5 rounded-full bg-pitch-500/15 border border-pitch-500/40 px-2.5 py-0.5 text-[11px] font-bold text-pitch-400">
                          <span className="h-1.5 w-1.5 rounded-full bg-pitch-400 animate-pulse-live" />
                          Running ({st?.interval_seconds ?? 2.5}s)
                        </span>
                      ) : (
                        <span className="rounded-full bg-navy-800 border border-navy-600 px-2.5 py-0.5 text-[11px] text-slate-400">
                          Stopped
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-4">
                      <div className="flex items-center justify-end gap-1.5 flex-wrap">
                        {!running ? (
                          <button
                            onClick={() => handleSimAction(m.id, "start")}
                            disabled={busyMatch === `${m.id}-start`}
                            className="btn-primary !px-2.5 !py-1.5 text-xs"
                          >
                            <Play className="h-3 w-3" />
                            Start
                          </button>
                        ) : (
                          <button
                            onClick={() => handleSimAction(m.id, "stop")}
                            disabled={busyMatch === `${m.id}-stop`}
                            className="btn-secondary !px-2.5 !py-1.5 text-xs !border-rose-500/40 !text-rose-300"
                          >
                            <Square className="h-3 w-3" />
                            Stop
                          </button>
                        )}
                        <button
                          onClick={() => handleSimAction(m.id, "step")}
                          disabled={busyMatch === `${m.id}-step`}
                          className="btn-secondary !px-2.5 !py-1.5 text-xs"
                          title="Generate single delivery"
                        >
                          <StepForward className="h-3 w-3" />
                          +1 Ball
                        </button>
                        <button
                          onClick={() => handleSimAction(m.id, "reset")}
                          disabled={busyMatch === `${m.id}-reset`}
                          className="btn-secondary !px-2.5 !py-1.5 text-xs"
                          title="Reset match to ball 0"
                        >
                          <RotateCcw className="h-3 w-3" />
                          Reset
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      {/* User Management */}
      <section className="card-surface overflow-hidden">
        <div className="px-5 py-4 border-b border-navy-800">
          <h2 className="font-display font-bold text-base text-white">User Management</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-[11px] uppercase tracking-wider text-slate-400 border-b border-navy-800 bg-navy-950/40">
                <th className="py-3 px-4 text-left">Name</th>
                <th className="py-3 px-4 text-left">Email</th>
                <th className="py-3 px-3 text-left">Role</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800/60">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-2.5 px-4 font-medium text-white">{u.name}</td>
                  <td className="py-2.5 px-4 text-slate-400">{u.email}</td>
                  <td className="py-2.5 px-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                        u.role === "admin"
                          ? "bg-amber-500/20 text-amber-300"
                          : "bg-navy-800 text-slate-300"
                      }`}
                    >
                      {u.role}
                    </span>
                  </td>
                  <td className="py-2.5 px-4 text-right">
                    <button
                      onClick={() => handleRoleToggle(u)}
                      className="btn-secondary !px-2.5 !py-1 text-xs"
                    >
                      Make {u.role === "admin" ? "Fan" : "Admin"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
