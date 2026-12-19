import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../api/client";
import type { AskResponse } from "../api/types";
import { errText, useLoad } from "../hooks";
import { useT } from "../i18n";
import { Spinner } from "../components/Status";

type Turn = { q: string; a?: AskResponse; error?: string };

export default function Assistant() {
  const t = useT();
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const courses = useLoad(() => api.courses(), []);
  const courseId = Number(params.get("course")) || courses.data?.[0]?.id;
  const course = courses.data?.find((c) => c.id === courseId);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [question, setQuestion] = useState(""); const [busy, setBusy] = useState(false);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { setTurns([]); }, [courseId]);
  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [turns]);

  const ask = async (e: FormEvent) => {
    e.preventDefault();
    const q = question.trim();
    if (!q || !courseId || busy) return;
    setQuestion(""); setBusy(true); setTurns((prev) => [...prev, { q }]);
    try { const a = await api.ask(courseId, q); setTurns((prev) => prev.map((x, i) => (i === prev.length - 1 ? { ...x, a } : x))); }
    catch (err) { setTurns((prev) => prev.map((x, i) => (i === prev.length - 1 ? { ...x, error: errText(err) } : x))); }
    finally { setBusy(false); }
  };
  const startConcept = async (conceptId: number) => {
    if (!courseId) return;
    const s = await api.startSession(courseId, conceptId); navigate(`/teachback/${s.id}`);
  };

  if (courses.loading) return <Spinner />;
  if (!courses.data?.length) return <div className="card dashed"><p>{t("Add a course and upload materials first.")} <Link to="/courses">{t("Go to courses")}</Link></p></div>;

  return (
    <div className="stack-lg">
      <div className="row between">
        <div><span className="eyebrow">{t("Course assistant")}</span><h1 className="h1">{t("Ask your materials")}</h1><p className="muted">{t("Answers come from your uploaded materials, with sources.")}</p></div>
        <select className="input" style={{ width: "auto" }} aria-label={t("Course")} value={courseId} onChange={(e) => setParams({ course: e.target.value })}>
          {courses.data.map((c) => <option key={c.id} value={c.id}>{c.title}{c.description ? ` · ${c.description}` : ""}</option>)}
        </select>
      </div>
      <div className="stack" style={{ minHeight: 280 }}>
        {turns.length === 0 && <div className="card dashed"><p className="muted">{t("Try: “What are the main ideas in {course}?”", { course: course?.title ?? t("this course") })}</p></div>}
        {turns.map((turn, i) => (
          <div key={i} className="stack" style={{ gap: 12 }}>
            <div className="chat-q">{turn.q}</div>
            {turn.error && <div className="error-box" role="alert">{turn.error}</div>}
            {!turn.a && !turn.error && <Spinner label={t("Reading your materials…")} />}
            {turn.a && (
              <div className="chat-a stack" style={{ gap: 12 }}>
                {!turn.a.answerable && <span className="status dashed" style={{ background: "#ECEAF3", color: "#3B3350", alignSelf: "flex-start" }}>{t("Not covered in your materials")}</span>}
                <p style={{ whiteSpace: "pre-wrap" }}>{turn.a.answer}</p>
                {turn.a.sources.length > 0 && (
                  <div className="inset stack" style={{ gap: 8 }}>
                    <p className="eyebrow" style={{ color: "var(--ink-muted)" }}>{t("Sources used")}</p>
                    {turn.a.sources.map((s) => (
                      <div key={s.index}><p className="body-sm"><b>{s.index} · {s.material_title}</b>{s.location ? ` · ${s.location}` : ""}</p><p className="caption">{s.excerpt}</p></div>
                    ))}
                  </div>
                )}
                {turn.a.suggested_concept_id && <div><button className="btn" onClick={() => startConcept(turn.a!.suggested_concept_id!)}>{t("Try explaining it yourself")}</button></div>}
              </div>
            )}
          </div>
        ))}
        <div ref={end} />
      </div>
      <form className="row" style={{ flexWrap: "nowrap" }} onSubmit={ask}>
        <input className="input" aria-label={t("Your question")} value={question} onChange={(e) => setQuestion(e.target.value)} placeholder={t("Ask a question about {course}", { course: course?.title ?? t("your course") })} />
        <button className="btn primary" disabled={busy || !question.trim()}>{t("Send")}</button>
      </form>
    </div>
  );
}
