import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  Activity,
  LogOut,
  Menu,
  Shield,
  Trophy,
  User as UserIcon,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function Navbar() {
  const { user, isAdmin, logout } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);

  const handleLogout = () => {
    logout();
    setMenuOpen(false);
    navigate("/");
  };

  const navClass = ({ isActive }) =>
    `flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
      isActive
        ? "bg-pitch-500/15 text-pitch-400"
        : "text-slate-300 hover:bg-navy-800 hover:text-white"
    }`;

  return (
    <header className="sticky top-0 z-40 border-b border-navy-800/80 bg-navy-950/85 backdrop-blur-md">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        <Link
          to="/"
          className="flex items-center gap-2.5 group shrink-0"
          aria-label="Krikbuzz Live Home"
        >
          <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-pitch-400 to-emerald-600 flex items-center justify-center shadow-lg shadow-pitch-500/20">
            <Activity className="h-5 w-5 text-navy-950 stroke-[2.5]" />
          </div>
          <div className="leading-none">
            <span className="font-display font-bold text-lg tracking-tight text-white">
              Krikbuzz
            </span>
            <span className="ml-1.5 rounded bg-pitch-500/20 px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-pitch-400">
              Live
            </span>
          </div>
        </Link>

        {/* Desktop Nav */}
        <nav className="hidden md:flex items-center gap-1" aria-label="Main navigation">
          <NavLink to="/" end className={navClass}>
            Matches
          </NavLink>
          <NavLink to="/matches/demo" className={navClass}>
            <span className="h-2 w-2 rounded-full bg-rose-500 animate-pulse-live" />
            Live Centre
          </NavLink>
          <NavLink to="/leaderboard" className={navClass}>
            <Trophy className="h-4 w-4" />
            Leaderboard
          </NavLink>
          {isAdmin && (
            <NavLink to="/admin" className={navClass}>
              <Shield className="h-4 w-4" />
              Admin
            </NavLink>
          )}
        </nav>

        {/* Auth Actions */}
        <div className="hidden md:flex items-center gap-2">
          {user ? (
            <>
              <Link
                to="/profile"
                className="flex items-center gap-2 rounded-xl border border-navy-700 bg-navy-900 px-3 py-1.5 text-sm hover:border-pitch-500/50 transition"
              >
                <UserIcon className="h-4 w-4 text-pitch-400" />
                <span className="font-medium text-slate-100 max-w-[120px] truncate">
                  {user.name}
                </span>
                {isAdmin && (
                  <span className="rounded bg-amber-500/20 px-1.5 py-0.5 text-[10px] font-bold uppercase text-amber-300">
                    Admin
                  </span>
                )}
              </Link>
              <button
                onClick={handleLogout}
                className="btn-secondary !px-3 !py-1.5 text-xs"
                title="Sign out"
              >
                <LogOut className="h-3.5 w-3.5" />
                Logout
              </button>
            </>
          ) : (
            <>
              <Link to="/login" className="btn-secondary !py-2 !px-3.5 text-sm">
                Log in
              </Link>
              <Link to="/signup" className="btn-primary !py-2 !px-3.5 text-sm">
                Sign up
              </Link>
            </>
          )}
        </div>

        {/* Mobile menu button */}
        <button
          onClick={() => setMenuOpen((o) => !o)}
          className="md:hidden rounded-lg p-2 text-slate-300 hover:bg-navy-800"
          aria-label="Toggle navigation menu"
          aria-expanded={menuOpen}
        >
          {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {/* Mobile Drawer */}
      {menuOpen && (
        <div className="md:hidden border-t border-navy-800 bg-navy-950 px-4 py-3 space-y-1">
          <NavLink to="/" end className={navClass} onClick={() => setMenuOpen(false)}>
            Matches
          </NavLink>
          <NavLink to="/matches/demo" className={navClass} onClick={() => setMenuOpen(false)}>
            <span className="h-2 w-2 rounded-full bg-rose-500 animate-pulse-live" />
            Live Centre
          </NavLink>
          <NavLink to="/leaderboard" className={navClass} onClick={() => setMenuOpen(false)}>
            <Trophy className="h-4 w-4" />
            Leaderboard
          </NavLink>
          {isAdmin && (
            <NavLink to="/admin" className={navClass} onClick={() => setMenuOpen(false)}>
              <Shield className="h-4 w-4" />
              Admin Dashboard
            </NavLink>
          )}
          <div className="pt-2 border-t border-navy-800 flex flex-col gap-2">
            {user ? (
              <>
                <Link
                  to="/profile"
                  onClick={() => setMenuOpen(false)}
                  className="btn-secondary w-full justify-start"
                >
                  <UserIcon className="h-4 w-4 text-pitch-400" />
                  {user.name} ({user.role})
                </Link>
                <button onClick={handleLogout} className="btn-secondary w-full justify-start text-rose-300">
                  <LogOut className="h-4 w-4" />
                  Logout
                </button>
              </>
            ) : (
              <div className="grid grid-cols-2 gap-2">
                <Link to="/login" onClick={() => setMenuOpen(false)} className="btn-secondary">
                  Log in
                </Link>
                <Link to="/signup" onClick={() => setMenuOpen(false)} className="btn-primary">
                  Sign up
                </Link>
              </div>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
