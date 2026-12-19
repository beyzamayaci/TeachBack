import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { errText, useLoad } from "../hooks";
import { useT } from "../i18n";
import { PlusIcon } from "../components/Icons";
import { CourseBar, Spinner } from "../components/Status";

export default function Courses() {
  const t = useT();
  const { data, error, loading, reload } = useLoad(() => api.courses(), []);
  const [adding, setAdding] = useState(false);
  const [title, setTitle] = useState(""); const [code, setCode] = useState("");
  const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false);

  const create = async (e: FormEvent) => {
    e.preventDefault(); setBusy(true); setErr(null);
    try { await api.createCourse({ title: title.trim(), description: code.trim() || null }); setTitle(""); setCode(""); setAdding(false); await reload(); }
    catch (x) { setErr(errText(x)); } finally { setBusy(false); }
  };

  return (
    <div className="stack-lg">
      <div className="row between">
        <div><span className="eyebrow">{t("Courses")}</span><h1 className="h1">{t("Your courses")}</h1></div>
        <button className="btn primary" onClick={() => setAdding(!adding)}><PlusIcon />{t("Add a course")}</button>
      </div>
      {adding && (
        <form className="card stack fade" onSubmit={create}>
          <div className="grid grid-2">
            <div className="field"><label htmlFor="ct">{t("Course name")}</label><input id="ct" className="input" required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Operating Systems" /></div>
            <div className="field"><label htmlFor="cc">{t("Course code")} <span className="muted">{t("(optional)")}</span></label><input id="cc" className="input" value={code} onChange={(e) => setCode(e.target.value)} placeholder="CENG 301" /></div>
          </div>
          {err && <div className="error-box" role="alert">{err}</div>}
          <div className="row"><button className="btn primary" disabled={busy || !title.trim()}>{t("Create course")}</button><button type="button" className="btn" onClick={() => setAdding(false)}>{t("Cancel")}</button></div>
        </form>
      )}
      {loading ? <Spinner /> : error ? <div className="error-box">{error}</div> : (
        <div className="grid grid-3">
          {data!.map((c) => (
            <Link key={c.id} to={`/courses/${c.id}`} className="card stack" style={{ color: "var(--ink)", borderStyle: c.material_count === 0 ? "dashed" : "solid" }}>
              <div className="row between"><span className="eyebrow">{c.description ?? t("Course")}</span><span className="caption">{t("{n} materials", { n: c.material_count })}</span></div>
              <h3 className="h3">{c.title}</h3>
              {c.material_count === 0 ? <p className="body-sm muted">{t("No materials yet. Drop in slides or notes to unlock your concept map.")}</p> : <CourseBar counts={c.status_counts} total={c.concept_count} />}
            </Link>
          ))}
          {data!.length === 0 && <div className="card dashed"><p>{t("No courses yet. Add one to get started.")}</p></div>}
        </div>
      )}
    </div>
  );
}
