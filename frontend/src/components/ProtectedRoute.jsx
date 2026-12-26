import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function ProtectedRoute({ children, adminOnly = false }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[50vh]">
        <div className="h-8 w-8 rounded-full border-2 border-pitch-500 border-t-transparent animate-spin" />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (adminOnly && user.role !== "admin") {
    return (
      <div className="max-w-lg mx-auto my-16 card-surface p-8 text-center">
        <h2 className="text-xl font-display font-bold text-rose-400">
          Admin Access Required
        </h2>
        <p className="mt-2 text-sm text-slate-400">
          Your account ({user.role}) does not have permission to access the
          administrator dashboard.
        </p>
      </div>
    );
  }

  return children;
}
