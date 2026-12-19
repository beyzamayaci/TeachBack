import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { errText, formatDate, useLoad } from "../hooks";
import { useT } from "../i18n";
import { Spinner, StateChip } from "../components/Status";

/** Pick a course and a concept to start (or resume) a TeachBack. */
export default function TeachbackHome() {
  const t = useT();
  const navigate = useNavigate();
  const courses = useLoad(() => api.courses(), []);
  const sessions = useLoad(() => api.dashboard().then((d) => d.recent_sessions), []);
  const [courseId, setCourseId] = useState<number | null>(null);
  const id = courseId ?? courses.data?.[0]?.id ?? null;
  const concepts = useLoad(() => (id ? api.concepts(id) : Promise.resolve([])), [id]);
  const [err, setErr] = useState<string | null>(null);

  const start = async (conceptId: number) => {
    if (!id) return;
    try { const s = await api.startSession(id, conceptId); navigate(`/teachback/${s.id}`); } catch (e) { setErr(errText(e)); }
  };
  if (courses.loading) return <Spinner />;
  if (!courses.data?.length) return <div className="card dashed"><p>{t("Add a course first.")} <Link to="/courses">{t("Go to courses")}</Link></p></div>;

  return (
    <div className="stack-lg">
      <div className="row between">
        <div><span className="eyebrow">TeachBack</span><h1 className="h1">{t("Pick a concept to explain")}</h1></div>
        <select className="input" style={{ width: "auto" }} aria-label={t("Course")} value={id ?? ""} onChange={(e) => setCourseId(Number(e.target.value))}>
          {courses.data.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
        </select>
      </div>
      {err && <div className="error-box" role="alert">{err}</div>}
      {concepts.loading ? <Spinner /> : concepts.data?.length === 0 ? (
        <div className="card dashed"><p>{t("No concepts yet.")} <Link to={`/courses/${id}`}>{t("Add materials and find concepts first")}</Link></p></div>
      ) : (
        <div className="grid grid-2">
          {concepts.data?.map((c) => (
            <div key={c.id} className="card sm row between">
              <div><h3 className="h3" style={{ fontSize: 18 }}>{c.name}</h3><StateChip state={c.state.status} /></div>
              <button className="btn primary" onClick={() => start(c.id)}>{t("Start")}</button>
            </div>
          ))}
        </div>
      )}
      {sessions.data && sessions.data.length > 0 && (
        <section className="stack">
          <p className="eyebrow">{t("Recent sessions")}</p>
          <div className="card divided" style={{ padding: "8px 24px" }}>
            {sessions.data.map((s) => (
              <Link key={s.id} to={s.status === "active" ? `/teachback/${s.id}` : `/teachback/${s.id}/feedback`} className="row between" style={{ padding: "12px 0", color: "var(--ink)" }}>
                <span><b>{s.concept_name}</b><br /><span className="caption">{formatDate(s.updated_at)}</span></span>
                <span className="chip">{s.status === "active" ? t("Continue") : t("See feedback")}</span>
              </Link>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
