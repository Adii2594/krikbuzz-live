import { useEffect, useState } from "react";
import { matchApi } from "../api/client";
import LeaderboardPanel from "../components/LeaderboardPanel";
import { Trophy } from "lucide-react";

export default function LeaderboardPage() {
  const [matches, setMatches] = useState([]);
  const [selectedMatch, setSelectedMatch] = useState("demo");
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    matchApi
      .list()
      .then((data) => {
        setMatches(data);
        if (data.length > 0 && !data.some((m) => m.id === "demo")) {
          setSelectedMatch(data[0].id);
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    matchApi
      .leaderboard(selectedMatch)
      .then((res) => setEntries(res.entries || []))
      .catch(() => setEntries([]))
      .finally(() => setLoading(false));
  }, [selectedMatch]);

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-display font-bold text-white flex items-center gap-2.5">
            <Trophy className="h-6 w-6 text-amber-400" />
            Live Prediction Leaderboard
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Rankings update automatically after every completed over.
          </p>
        </div>

        <select
          value={selectedMatch}
          onChange={(e) => setSelectedMatch(e.target.value)}
          className="input-field sm:w-64"
          aria-label="Select match leaderboard"
        >
          {matches.map((m) => (
            <option key={m.id} value={m.id}>
              {m.team_a_short} vs {m.team_b_short} ({m.status})
            </option>
          ))}
        </select>
      </div>

      <LeaderboardPanel entries={entries} loading={loading} />
    </div>
  );
}
