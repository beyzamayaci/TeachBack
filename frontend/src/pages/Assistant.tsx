import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../api/client";
import type { AskResponse } from "../api/types";
import { errText, useLoad } from "../hooks";
import { Spinner } from "../components/Status";

type Turn = { q: string; a?: AskResponse; error?: string };

export default function Assistant() {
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
    setQuestion(""); setBusy(true); setTurns((t) => [...t, { q }]);
    try { const a = await api.ask(courseId, q); setTurns((t) => t.map((x, i) => (i === t.length - 1 ? { ...x, a } : x))); }
    catch (err) { setTurns((t) => t.map((x, i) => (i === t.length - 1 ? { ...x, error: errText(err) } : x))); }
    finally { setBusy(false); }
  };
  const startConcept = async (conceptId: number) => {
    if (!courseId) return;
    const s = await api.startSession(courseId, conceptId); navigate(`/teachback/${s.id}`);
  };

  if (courses.loading) return <Spinner />;
  if (!courses.data?.length) return <div className="card dashed"><p>Add a course and upload materials first. <Link to="/courses">Go to courses</Link></p></div>;

  return (
    <div className="stack-lg">
      <div className="row between">
        <div><span className="eyebrow">Course assistant</span><h1 className="h1">Ask your materials</h1><p className="muted">Answers come from your uploaded materials, with sources.</p></div>
        <select className="input" style={{ width: "auto" }} aria-label="Course" value={courseId} onChange={(e) => setParams({ course: e.target.value })}>
          {courses.data.map((c) => <option key={c.id} value={c.id}>{c.title}{c.description ? ` · ${c.description}` : ""}</option>)}
        </select>
      </div>
      <div className="stack" style={{ minHeight: 280 }}>
        {turns.length === 0 && <div className="card dashed"><p className="muted">Try: “What are the main ideas in {course?.title ?? "this course"}?”</p></div>}
        {turns.map((t, i) => (
          <div key={i} className="stack" style={{ gap: 12 }}>
            <div className="chat-q">{t.q}</div>
            {t.error && <div className="error-box" role="alert">{t.error}</div>}
            {!t.a && !t.error && <Spinner label="Reading your materials…" />}
            {t.a && (
              <div className="chat-a stack" style={{ gap: 12 }}>
                {!t.a.answerable && <span className="status dashed" style={{ background: "#ECEAF3", color: "#3B3350", alignSelf: "flex-start" }}>Not covered in your materials</span>}
                <p style={{ whiteSpace: "pre-wrap" }}>{t.a.answer}</p>
                {t.a.sources.length > 0 && (
                  <div className="inset stack" style={{ gap: 8 }}>
                    <p className="eyebrow" style={{ color: "var(--ink-muted)" }}>Sources used</p>
                    {t.a.sources.map((s) => (
                      <div key={s.index}><p className="body-sm"><b>{s.index} · {s.material_title}</b>{s.location ? ` · ${s.location}` : ""}</p><p className="caption">{s.excerpt}</p></div>
                    ))}
                  </div>
                )}
                {t.a.suggested_concept_id && <div><button className="btn" onClick={() => startConcept(t.a!.suggested_concept_id!)}>Try explaining it yourself</button></div>}
              </div>
            )}
          </div>
        ))}
        <div ref={end} />
      </div>
      <form className="row" style={{ flexWrap: "nowrap" }} onSubmit={ask}>
        <input className="input" aria-label="Your question" value={question} onChange={(e) => setQuestion(e.target.value)} placeholder={`Ask a question about ${course?.title ?? "your course"}`} />
        <button className="btn primary" disabled={busy || !question.trim()}>Send</button>
      </form>
    </div>
  );
}
