import { Link } from "react-router-dom";
import { Activity } from "lucide-react";

export default function Footer() {
  return (
    <footer className="border-t border-navy-800/80 bg-navy-950/60 mt-16">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-500">
        <div className="flex items-center gap-2">
          <Activity className="h-4 w-4 text-pitch-500" />
          <span className="font-semibold text-slate-300">Krikbuzz Live</span>
          <span>• Real-Time Cricket Match Centre</span>
        </div>
        <div className="flex items-center gap-5">
          <Link to="/" className="hover:text-pitch-400 transition">
            Matches
          </Link>
          <Link to="/matches/demo" className="hover:text-pitch-400 transition">
            Live Centre
          </Link>
          <Link to="/leaderboard" className="hover:text-pitch-400 transition">
            Leaderboard
          </Link>
          <span>FastAPI • PostgreSQL • Redis • WebSockets</span>
        </div>
      </div>
    </footer>
  );
}
