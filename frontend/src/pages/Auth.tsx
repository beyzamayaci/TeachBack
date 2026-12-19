import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { errText } from "../hooks";
import { useAuth } from "../auth/AuthContext";
import { LangSwitch, useT } from "../i18n";
import { LogoMark } from "../components/Icons";
import { StandingRobot } from "../components/Robot";

function Shell({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  const t = useT();
  return (
    <div className="grid" style={{ gridTemplateColumns: "minmax(0,1fr) minmax(0,1fr)", gap: 0, minHeight: "100vh" }}>
      <aside className="on-plum stack" style={{ background: "var(--plum)", color: "#fff", padding: "40px 56px", justifyContent: "space-between", gap: 40, position: "relative", overflow: "hidden" }}>
        <Link to="/" className="brand" style={{ color: "#fff" }}><LogoMark />TeachBack</Link>
        <div className="stack" style={{ gap: 24 }}>
          <h1 className="display-lg" style={{ fontSize: 48, lineHeight: "52px" }}>{t("Explain it in your own words.")} <span className="accent">{t("See what you really know.")}</span></h1>
          <p className="body-lg" style={{ color: "var(--plum-text)" }}>{t("TeachBack reads your course materials, listens to your explanation, and shows you what is solid, what is missing, and what is still unclear.")}</p>
          <ol className="stack" style={{ gap: 12, listStyle: "none", padding: 0, margin: 0 }}>
            {["Explain a concept in your own words", "See what is correct, missing, or unclear", "Follow a path that fits what you showed"].map((line, i) => (
              <li key={line} className="row" style={{ flexWrap: "nowrap" }}><span className="rank">{i + 1}</span><span>{t(line)}</span></li>
            ))}
          </ol>
        </div>
        <p className="caption" style={{ color: "var(--plum-text)", maxWidth: "55%" }}>{t("Your explanations stay private to your account.")}</p>
        <div className="auth-robot" aria-hidden="true"><StandingRobot width={190} /></div>
      </aside>
      <section style={{ padding: "64px 56px", display: "flex", alignItems: "center", justifyContent: "center", position: "relative" }}>
        <div style={{ position: "absolute", top: 20, right: 24 }}><LangSwitch /></div>
        <div className="stack" style={{ width: "100%", maxWidth: 420, gap: 20 }}>
          <div><h2 className="h1" style={{ fontSize: 34, lineHeight: "38px" }}>{title}</h2><p className="muted">{subtitle}</p></div>
          {children}
        </div>
      </section>
    </div>
  );
}

export function Signup() {
  const t = useT();
  const { user, register } = useAuth();
  const navigate = useNavigate();
  const [full_name, setName] = useState(""); const [email, setEmail] = useState(""); const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  if (user) return <Navigate to="/app" replace />;

  const submit = async (e: FormEvent) => {
    e.preventDefault(); setError(null);
    if (password.length < 10) { setError(t("Your password needs at least 10 characters.")); return; }
    setBusy(true);
    try { await register(full_name.trim(), email.trim(), password); navigate("/app"); }
    catch (err) { setError(errText(err)); setBusy(false); }
  };
  return (
    <Shell title={t("Create your account")} subtitle={t("It takes a minute. We'll ask about your learning history right after.")}>
      <form className="stack" onSubmit={submit}>
        <div className="field"><label htmlFor="n">{t("Full name")}</label><input id="n" className="input" required autoComplete="name" value={full_name} onChange={(e) => setName(e.target.value)} /></div>
        <div className="field"><label htmlFor="e">{t("University email")}</label><input id="e" type="email" className="input" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
        <div className="field"><label htmlFor="p">{t("Password")}</label><input id="p" type="password" className="input" required minLength={10} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} /><span className="hint">{t("At least 10 characters.")}</span></div>
        {error && <div className="error-box" role="alert">{error}</div>}
        <button className="btn primary" disabled={busy}>{busy ? t("Creating…") : t("Create account")}</button>
        <p className="body-sm" style={{ textAlign: "center" }}>{t("Already have an account?")} <Link to="/login">{t("Log in")}</Link></p>
      </form>
    </Shell>
  );
}

export function Login() {
  const t = useT();
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState(""); const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  if (user) return <Navigate to="/app" replace />;

  const submit = async (e: FormEvent) => {
    e.preventDefault(); setError(null); setBusy(true);
    try { await login(email.trim(), password); navigate("/app"); }
    catch (err) { setError(errText(err)); setBusy(false); }
  };
  return (
    <Shell title={t("Welcome back")} subtitle={t("Log in to pick up where you left off.")}>
      <form className="stack" onSubmit={submit}>
        <div className="field"><label htmlFor="e">{t("University email")}</label><input id="e" type="email" className="input" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
        <div className="field"><label htmlFor="p">{t("Password")}</label><input id="p" type="password" className="input" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} /></div>
        {error && <div className="error-box" role="alert">{error}</div>}
        <button className="btn primary" disabled={busy}>{busy ? t("Logging in…") : t("Log in")}</button>
        <p className="body-sm" style={{ textAlign: "center" }}>{t("New here?")} <Link to="/signup">{t("Create an account")}</Link></p>
      </form>
    </Shell>
  );
}
