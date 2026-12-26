import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Activity, Home, MessageCircle, PlayCircle, Search, Sparkles, Target, Trophy, User, Shield } from "lucide-react";
import { matchApi } from "../api/client";
import { useAuth } from "../context/AuthContext";

const ITEMS = [
  ["/", "Home", Home],
  ["/matches/demo", "Live Matches", PlayCircle],
  ["/matches/demo#predictions", "Predictions", Target],
  ["/leaderboard", "Leaderboard", Trophy],
  ["/matches/demo#chat", "Fan Chat", MessageCircle],
  ["/matches/demo#ask", "Ask the Match", Sparkles],
  ["/profile", "Profile", User],
];

export default function Sidebar() {
  const { pathname, hash } = useLocation();
  const { isAdmin } = useAuth();
  const items = isAdmin ? [...ITEMS, ["/admin", "Admin", Shield]] : ITEMS;
  return (
    <aside className="lg:w-60 lg:min-h-screen shrink-0 bg-[#061231] border-b lg:border-b-0 lg:border-r border-blue-900/60 p-3 lg:p-4">
      <Link to="/" className="flex items-center gap-2 text-xl font-extrabold leading-tight text-white">
        <Activity className="h-9 w-9 text-sky-400" />
        <span>Krikbuzz<br /><span className="text-cyan-400">Live</span></span>
      </Link>
      <nav className="mt-3 lg:mt-6 flex lg:flex-col gap-1 overflow-x-auto">
        {items.map(([to, label, Icon]) => (
          <Link key={label} to={to}
            className={`flex items-center gap-3 whitespace-nowrap rounded-full px-4 py-2.5 text-sm font-medium ${
              pathname + hash === to ? "bg-gradient-to-r from-blue-600 to-sky-500 text-white" : "text-slate-200 hover:bg-blue-900/40"
            }`}>
            <Icon className="h-5 w-5" /> {label}
          </Link>
        ))}
      </nav>
      <div className="hidden lg:block mt-6 rounded-2xl border border-blue-700/60 bg-blue-950/60 p-4 text-center">
        <Trophy className="mx-auto h-10 w-10 text-amber-400" />
        <p className="mt-2 font-bold text-amber-300">Play. Predict. Win!</p>
        <p className="mt-1 text-xs text-slate-300">Earn points and climb the leaderboard</p>
        <Link to="/signup" className="mt-3 inline-block rounded-full bg-sky-500 px-5 py-2 text-sm font-bold text-white">Join Now</Link>
      </div>
    </aside>
  );
}

export function TopBar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const { hash, pathname } = useLocation();
  const [matches, setMatches] = useState([]);
  const [query, setQuery] = useState("");

  useEffect(() => {
    matchApi.list().then((r) => setMatches(Array.isArray(r) ? r : r.matches || [])).catch(() => {});
  }, []);
  useEffect(() => {
    if (!hash) return undefined;
    const timer = setTimeout(() => document.querySelector(hash)?.scrollIntoView({ behavior: "smooth" }), 600);
    return () => clearTimeout(timer);
  }, [hash, pathname]);

  function search(e) {
    e.preventDefault();
    const q = query.trim().toLowerCase();
    const found = q && matches.find((m) => `${m.title} ${m.team_a} ${m.team_b}`.toLowerCase().includes(q));
    if (found) navigate(`/matches/${found.id}`);
  }

  return (
    <header className="flex items-center justify-between gap-3 px-4 py-3">
      <form onSubmit={search} className="flex flex-1 max-w-md items-center gap-2 rounded-full border border-blue-900 bg-blue-950/60 px-4 py-2">
        <Search className="h-4 w-4 text-slate-400" />
        <input value={query} onChange={(e) => setQuery(e.target.value)} aria-label="Search matches"
          placeholder="Search matches, teams..." className="min-w-0 flex-1 bg-transparent text-sm outline-none" />
      </form>
      {user ? (
        <div className="flex items-center gap-2 text-sm">
          <span className="grid h-9 w-9 place-items-center rounded-full bg-sky-600 font-bold">{(user.name || "?")[0]}</span>
          <span className="hidden sm:inline font-semibold">{user.name}</span>
          <button onClick={() => { logout(); navigate("/"); }} className="text-slate-400 hover:text-white">Log out</button>
        </div>
      ) : (
        <Link to="/login" className="rounded-full bg-sky-500 px-4 py-2 text-sm font-bold text-white">Log in</Link>
      )}
    </header>
  );
}
