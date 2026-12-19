import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../api/client";
import type { AskResponse } from "../api/types";
import { errText, useLoad } from "../hooks";
import { useT } from "../i18n";
import { Spinner } from "../components/Status";
import { RobotAvatar } from "../components/Robot";

type Turn = { q: string; a?: AskResponse; error?: string };

/** Shows the answer as if the robot were saying it: letters appear quickly. The full text is always there for screen readers. */
function Spoken({ text, onDone }: { text: string; onDone: () => void }) {
  const reduce = typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const [shown, setShown] = useState(reduce ? text.length : 0);
  useEffect(() => {
    if (reduce) { onDone(); return; }
    const step = Math.max(2, Math.ceil(text.length / 90)); // about 1.5 seconds for any length
    const id = window.setInterval(() => {
      setShown((n) => {
        const next = Math.min(text.length, n + step);
        if (next >= text.length) { window.clearInterval(id); onDone(); }
        return next;
      });
    }, 16);
    return () => window.clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [text]);
  return (<><span className="sr-only">{text}</span><p aria-hidden="true" style={{ whiteSpace: "pre-wrap" }}>{text.slice(0, shown)}</p></>);
}

export default function Assistant() {
  const t = useT();
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const courses = useLoad(() => api.courses(), []);
  const courseId = Number(params.get("course")) || courses.data?.[0]?.id;
  const course = courses.data?.find((c) => c.id === courseId);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [question, setQuestion] = useState(""); const [busy, setBusy] = useState(false);
  const [talking, setTalking] = useState<number | null>(null); // index of the answer being "spoken"
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { setTurns([]); }, [courseId]);
  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [turns]);

  const ask = async (e: FormEvent) => {
    e.preventDefault();
    const q = question.trim();
    if (!q || !courseId || busy) return;
    setQuestion(""); setBusy(true); setTurns((prev) => [...prev, { q }]);
    try { const a = await api.ask(courseId, q); setTalking(turns.length); setTurns((prev) => prev.map((x, i) => (i === prev.length - 1 ? { ...x, a } : x))); }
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
            <div className="chat-q" style={{ alignSelf: "flex-end" }}>{turn.q}</div>
            {turn.error && <div className="error-box" role="alert">{turn.error}</div>}
            {!turn.a && !turn.error && (
              <div className="speech-row" role="status">
                <RobotAvatar talking />
                <div className="bubble"><span className="dots" aria-hidden="true"><i /><i /><i /></span><span className="sr-only">{t("Reading your materials…")}</span></div>
              </div>
            )}
            {turn.a && (
              <div className="speech-row">
                <RobotAvatar talking={talking === i} />
                <div className={`bubble stack${turn.a.answerable ? "" : " not-covered"}`} style={{ gap: 12 }}>
                  {!turn.a.answerable && <span className="status dashed" style={{ background: "#ECEAF3", color: "#3B3350", alignSelf: "flex-start" }}>{t("Not covered in your materials")}</span>}
                  <Spoken text={turn.a.answer} onDone={() => setTalking((cur) => (cur === i ? null : cur))} />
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
