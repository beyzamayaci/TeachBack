import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { AssessmentStatus, PathItem } from "../api/types";
import { errText, useLoad } from "../hooks";
import { getLang, useT } from "../i18n";
import { PATH_LABEL, Spinner, StatusChip } from "../components/Status";
import Analysis from "../components/Analysis";

const ACTION: Record<string, string> = { teachback: "Start", review: "Review", follow_up: "Answer", re_check: "Re-check" };
const toStatus = (s: string): AssessmentStatus => (["correct", "partially_correct", "incorrect", "uncertain", "not_mentioned"].includes(s) ? (s as AssessmentStatus) : "uncertain");

export default function Path() {
  const t = useT();
  const navigate = useNavigate();
  const courses = useLoad(() => api.courses(), []);
  const [picked, setPicked] = useState<number | null>(null);
  const id = picked ?? courses.data?.[0]?.id ?? null;
  const path = useLoad(() => (id ? api.path(id) : Promise.resolve([] as PathItem[])), [id]);
  const analysis = useLoad(() => (id ? api.analysis(id) : Promise.resolve(null)), [id]);
  const progress = useLoad(() => (id ? api.progress(id) : Promise.resolve(null)), [id]);
  const week = useLoad(() => api.dashboard(), []);
  const [err, setErr] = useState<string | null>(null);

  const go = async (item: PathItem) => {
    if (!id) return;
    try { const s = await api.startSession(id, item.concept_id); navigate(`/teachback/${s.id}`); } catch (e) { setErr(errText(e)); }
  };
  if (courses.loading) return <Spinner />;
  if (!courses.data?.length) return <div className="card dashed"><p>{t("Add a course first.")} <Link to="/courses">{t("Go to courses")}</Link></p></div>;
  const d = week.data;

  return (
    <div className="stack-lg">
      <div className="row between">
        <div className="stack" style={{ gap: 8 }}>
          <span className="eyebrow">{t("Learning path")}</span><h1 className="h1">{t("Your learning path")}</h1>
          <p className="muted" style={{ maxWidth: 620 }}>{t("We order topics by what you've shown and what builds on what. Each step says why it's here.")}</p>
        </div>
        <select className="input" style={{ width: "auto" }} aria-label={t("Course")} value={id ?? ""} onChange={(e) => setPicked(Number(e.target.value))}>
          {courses.data.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
        </select>
      </div>
      {err && <div className="error-box" role="alert">{err}</div>}

      <section className="card divided" style={{ padding: "8px 24px" }}>
        {path.loading && <div style={{ padding: 16 }}><Spinner /></div>}
        {path.data?.length === 0 && !path.loading && <p style={{ padding: 16 }} className="muted">{t("No concepts yet.")} <Link to={`/courses/${id}`}>{t("Add materials to build your path")}</Link></p>}
        {path.data?.map((p) => (
          <div key={p.concept_id} className="path-item">
            <span className="rank">{p.position}</span>
            <div className="stack" style={{ gap: 4, flex: 1 }}>
              <div className="row"><h3 className="h3" style={{ fontSize: 18 }}>{p.name}</h3>
                <span className={`chip${p.status === "up_next" || p.status === "re_check_due" ? " yellow" : p.status === "done" ? "" : " violet"}`}>{t(PATH_LABEL[p.status])}</span></div>
              <p className="body-sm muted">{t("Why")}: {p.reason}</p>
            </div>
            {p.activity && p.status !== "done" && p.status !== "unlocks_later" && p.status !== "later" && (
              <button className={`btn${p.status === "up_next" ? " primary" : ""}`} onClick={() => go(p)}>{t(ACTION[p.activity] ?? "Start")}</button>
            )}
          </div>
        ))}
      </section>

      {analysis.data && <Analysis data={analysis.data} />}

      <section className="stack">
        <h2 className="h2">{t("Progress")} <span className="accent">{t("over time")}</span></h2>
        <p className="muted">{t("We only compare sessions on the same concept.")}</p>
        <div className="grid grid-3">
          {progress.data?.comparisons.map((c) => (
            <div key={c.concept_id} className="card sm stack" style={{ gap: 8 }}>
              <h3 className="h3" style={{ fontSize: 18 }}>{c.name}</h3>
              <div className="row"><StatusChip status={toStatus(c.first_status)} /><span aria-hidden="true">→</span><StatusChip status={toStatus(c.latest_status)} /></div>
              <p className="caption">{t("Two sessions on the same concept.")}</p>
            </div>
          ))}
          {progress.data?.not_enough_evidence.map((c) => (
            <div key={c.concept_id} className="card sm dashed stack" style={{ gap: 8 }}>
              <h3 className="h3" style={{ fontSize: 18 }}>{c.name}</h3>
              <p className="caption">{t("First session. Not enough to compare yet. Come back after the review.")}</p>
            </div>
          ))}
          {progress.data && progress.data.comparisons.length + progress.data.not_enough_evidence.length === 0 && <div className="card dashed"><p className="body-sm muted">{t("Nothing to compare yet. Finish a TeachBack first.")}</p></div>}
        </div>
      </section>

      {d && (
        <section className="stack">
          <h2 className="h3">{t("This week")}</h2>
          <div className="week">
            {d.week_activity.map((x) => <div key={x.date} className={x.active ? "on" : ""}>{new Date(x.date + "T00:00:00").toLocaleDateString(getLang() === "tr" ? "tr-TR" : "en-GB", { weekday: "short" })}</div>)}
          </div>
          <p className="muted">{d.streak_days > 0 ? t("{n} in a row. One more today keeps it alive.", { n: t(d.streak_days === 1 ? "1 day" : "{n} days", { n: d.streak_days }) }) : t("Start a TeachBack today to begin a streak.")}</p>
        </section>
      )}
    </div>
  );
}
