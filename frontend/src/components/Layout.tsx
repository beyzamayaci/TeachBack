import { useEffect, useState } from "react";
import { Link, NavLink, Navigate, Outlet, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { onboardingKey, useAuth } from "../auth/AuthContext";
import { LangSwitch, useT } from "../i18n";
import ConfirmDialog from "./ConfirmDialog";
import { FlameIcon, LogoMark } from "./Icons";
import LearningHistoryModal, { profileKey, type LearningProfile } from "./LearningHistoryModal";

export default function Layout() {
  const t = useT();
  const navigate = useNavigate();
  const { user, loading, logout } = useAuth();
  const [showHistory, setShowHistory] = useState(false);
  const [confirmLogout, setConfirmLogout] = useState(false);
  const [streak, setStreak] = useState<number | null>(null);

  useEffect(() => {
    if (user && localStorage.getItem(onboardingKey(user.id)) === "pending") setShowHistory(true);
    if (user) api.dashboard().then((d) => setStreak(d.streak_days)).catch(() => {});
  }, [user]);

  if (loading) return <div className="page"><p className="muted">{t("Loading…")}</p></div>;
  if (!user) return <Navigate to="/login" replace />;

  const finish = (profile: LearningProfile | null) => {
    if (profile) {
      localStorage.setItem(profileKey(user.id), JSON.stringify(profile));
      // the profile also goes to the server, so same-school students can be grouped; a failure here never blocks the student
      api.saveProfile({
        university: profile.university, department: profile.department, year: profile.year, semester: profile.semester,
        past_courses: profile.pastCourses, share_with_community: profile.share,
      }).catch(() => {});
    }
    localStorage.setItem(onboardingKey(user.id), "done");
    setShowHistory(false);
  };
  const tabs = [
    { to: "/app", label: t("Home"), end: true },
    { to: "/courses", label: t("Courses") },
    { to: "/assistant", label: t("Assistant") },
    { to: "/teachback", label: "TeachBack" },
    { to: "/path", label: t("Learning path") },
    { to: "/community", label: t("Community") },
  ];

  return (
    <>
      <header className="nav">
        <div className="nav-inner">
          <Link to="/app" className="brand"><LogoMark />TeachBack</Link>
          <nav className="tabs" aria-label={t("Main")}>
            {tabs.map((x) => (
              <NavLink key={x.to} to={x.to} end={x.end} className={({ isActive }) => `tab${isActive ? " active" : ""}`}>{x.label}</NavLink>
            ))}
          </nav>
          <div className="row">
            <LangSwitch />
            {streak !== null && streak > 0 && <span className="chip yellow"><FlameIcon />{t("{n}-day streak", { n: streak })}</span>}
            <button className="avatar" onClick={() => setConfirmLogout(true)} title={t("Log out")} aria-label={t("Log out")} aria-haspopup="dialog">
              {user.full_name.charAt(0).toUpperCase()}
            </button>
          </div>
        </div>
      </header>
      <main className="page fade"><Outlet /></main>
      {showHistory && <LearningHistoryModal onSave={finish} onSkip={() => finish(null)} />}
      {confirmLogout && (
        <ConfirmDialog
          title={t("Log out?")} message={t("Are you sure you want to log out of TeachBack?")} confirmLabel={t("Yes, log out")}
          onCancel={() => setConfirmLogout(false)}
          onConfirm={() => { setConfirmLogout(false); logout(); navigate("/", { replace: true }); }}
        />
      )}
    </>
  );
}
