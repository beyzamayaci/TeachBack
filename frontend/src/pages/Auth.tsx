import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { ApiError } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import { LogoMark } from "../components/Icons";

function Shell({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <div className="grid" style={{ gridTemplateColumns: "minmax(0,1fr) minmax(0,1fr)", gap: 0, minHeight: "100vh" }}>
      <aside className="on-plum stack" style={{ background: "var(--plum)", color: "#fff", padding: "40px 56px", justifyContent: "space-between", gap: 40 }}>
        <Link to="/" className="brand" style={{ color: "#fff" }}><LogoMark />TeachBack</Link>
        <div className="stack" style={{ gap: 24 }}>
          <h1 className="display-lg" style={{ fontSize: 48, lineHeight: "52px" }}>Explain it in your own words. <span className="accent">See what you really know.</span></h1>
          <p className="body-lg" style={{ color: "var(--plum-text)" }}>TeachBack reads your course materials, listens to your explanation, and shows you what is solid, what is missing, and what is still unclear.</p>
          <ol className="stack" style={{ gap: 12, listStyle: "none", padding: 0, margin: 0 }}>
            {["Explain a concept in your own words", "See what is correct, missing, or unclear", "Follow a path that fits what you showed"].map((t, i) => (
              <li key={t} className="row" style={{ flexWrap: "nowrap" }}><span className="rank">{i + 1}</span><span>{t}</span></li>
            ))}
          </ol>
        </div>
        <p className="caption" style={{ color: "var(--plum-text)" }}>Your explanations stay private to your account.</p>
      </aside>
      <section style={{ padding: "64px 56px", display: "flex", alignItems: "center", justifyContent: "center" }}>
        <div className="stack" style={{ width: "100%", maxWidth: 420, gap: 20 }}>
          <div><h2 className="h1" style={{ fontSize: 34, lineHeight: "38px" }}>{title}</h2><p className="muted">{subtitle}</p></div>
          {children}
        </div>
      </section>
    </div>
  );
}

export function Signup() {
  const { user, register } = useAuth();
  const navigate = useNavigate();
  const [full_name, setName] = useState(""); const [email, setEmail] = useState(""); const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  if (user) return <Navigate to="/app" replace />;

  const submit = async (e: FormEvent) => {
    e.preventDefault(); setError(null);
    if (password.length < 10) { setError("Your password needs at least 10 characters."); return; }
    setBusy(true);
    try { await register(full_name.trim(), email.trim(), password); navigate("/app"); }
    catch (err) { setError(err instanceof ApiError ? err.message : "Could not create the account."); setBusy(false); }
  };
  return (
    <Shell title="Create your account" subtitle="It takes a minute. We'll ask about your learning history right after.">
      <form className="stack" onSubmit={submit}>
        <div className="field"><label htmlFor="n">Full name</label><input id="n" className="input" required autoComplete="name" value={full_name} onChange={(e) => setName(e.target.value)} /></div>
        <div className="field"><label htmlFor="e">University email</label><input id="e" type="email" className="input" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
        <div className="field"><label htmlFor="p">Password</label><input id="p" type="password" className="input" required minLength={10} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} /><span className="hint">At least 10 characters.</span></div>
        {error && <div className="error-box" role="alert">{error}</div>}
        <button className="btn primary" disabled={busy}>{busy ? "Creating…" : "Create account"}</button>
        <p className="body-sm" style={{ textAlign: "center" }}>Already have an account? <Link to="/login">Log in</Link></p>
      </form>
    </Shell>
  );
}

export function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState(""); const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  if (user) return <Navigate to="/app" replace />;

  const submit = async (e: FormEvent) => {
    e.preventDefault(); setError(null); setBusy(true);
    try { await login(email.trim(), password); navigate("/app"); }
    catch (err) { setError(err instanceof ApiError ? err.message : "Could not log in."); setBusy(false); }
  };
  return (
    <Shell title="Welcome back" subtitle="Log in to pick up where you left off.">
      <form className="stack" onSubmit={submit}>
        <div className="field"><label htmlFor="e">University email</label><input id="e" type="email" className="input" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
        <div className="field"><label htmlFor="p">Password</label><input id="p" type="password" className="input" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} /></div>
        {error && <div className="error-box" role="alert">{error}</div>}
        <button className="btn primary" disabled={busy}>{busy ? "Logging in…" : "Log in"}</button>
        <p className="body-sm" style={{ textAlign: "center" }}>New here? <Link to="/signup">Create an account</Link></p>
      </form>
    </Shell>
  );
}
