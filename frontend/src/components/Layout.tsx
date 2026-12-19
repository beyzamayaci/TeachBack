import { useState } from "react";
import { Link, NavLink, Navigate, Outlet } from "react-router-dom";
import { onboardingKey, useAuth } from "../auth/AuthContext";
import { FlameIcon, LogoMark } from "./Icons";
import LearningHistoryModal, { profileKey, type LearningProfile } from "./LearningHistoryModal";
import { api } from "../api/client";
import { useEffect } from "react";

const TABS = [
  { to: "/app", label: "Home", end: true },
  { to: "/courses", label: "Courses" },
  { to: "/assistant", label: "Assistant" },
  { to: "/teachback", label: "TeachBack" },
  { to: "/path", label: "Learning path" },
];

export default function Layout() {
  const { user, loading, logout } = useAuth();
  const [showHistory, setShowHistory] = useState(false);
  const [streak, setStreak] = useState<number | null>(null);

  useEffect(() => {
    if (user && localStorage.getItem(onboardingKey(user.id)) === "pending") setShowHistory(true);
    if (user) api.dashboard().then((d) => setStreak(d.streak_days)).catch(() => {});
  }, [user]);

  if (loading) return <div className="page"><p className="muted">Loading…</p></div>;
  if (!user) return <Navigate to="/login" replace />;

  const finish = (profile: LearningProfile | null) => {
    if (profile) localStorage.setItem(profileKey(user.id), JSON.stringify(profile));
    localStorage.setItem(onboardingKey(user.id), "done");
    setShowHistory(false);
  };

  return (
    <>
      <header className="nav">
        <div className="nav-inner">
          <Link to="/app" className="brand"><LogoMark />TeachBack</Link>
          <nav className="tabs" aria-label="Main">
            {TABS.map((t) => (
              <NavLink key={t.to} to={t.to} end={t.end} className={({ isActive }) => `tab${isActive ? " active" : ""}`}>{t.label}</NavLink>
            ))}
          </nav>
          <div className="row">
            {streak !== null && streak > 0 && <span className="chip yellow"><FlameIcon />{streak}-day streak</span>}
            <button className="avatar" onClick={logout} title="Log out" aria-label={`Log out ${user.full_name}`}>
              {user.full_name.charAt(0).toUpperCase()}
            </button>
          </div>
        </div>
      </header>
      <main className="page fade"><Outlet /></main>
      {showHistory && <LearningHistoryModal onSave={finish} onSkip={() => finish(null)} />}
    </>
  );
}
