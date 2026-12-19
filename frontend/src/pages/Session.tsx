import { useEffect, useMemo, useState } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import { api } from "../api/client";
import type { ConceptResult, SessionDetail } from "../api/types";
import { errText, useLoad } from "../hooks";
import { useT } from "../i18n";
import { StatusChip, Spinner } from "../components/Status";

const STEPS = ["Explain", "Analyse", "Follow-up", "Apply", "Review"];
type Phase = "explain" | "followup" | "apply";

function Stepper({ current }: { current: number }) {
  const t = useT();
  return (
    <ol className="stepper" aria-label={t("TeachBack steps")} style={{ listStyle: "none", padding: 0, margin: "0 0 24px" }}>
      {STEPS.map((s, i) => (
        <li key={s} className={`step${i === current ? " active" : i < current ? " done" : ""}`} aria-current={i === current ? "step" : undefined}>
          <b>{i + 1}</b>{t(s)}
        </li>
      ))}
    </ol>
  );
}

const words = (t: string) => (t.trim() ? t.trim().split(/\s+/).length : 0);

/** Latest result per concept from the evaluation messages (later messages win, but not_mentioned never overrides). */
function latestResults(detail: SessionDetail): ConceptResult[] {
  const map = new Map<number, ConceptResult>();
  for (const m of detail.messages) for (const r of m.concept_results ?? []) {
    const old = map.get(r.concept_id);
    if (r.status === "not_mentioned" && old) continue;
    if (r.status === "uncertain" && old && old.status !== "uncertain" && old.status !== "not_mentioned") continue;
    map.set(r.concept_id, r);
  }
  return [...map.values()];
}

export default function Session() {
  const t = useT();
  const id = Number(useParams().id);
  const navigate = useNavigate();
  const { data: detail, error, loading, reload } = useLoad(() => api.session(id), [id]);
  const [text, setText] = useState(""); const [busy, setBusy] = useState<string | null>(null); const [err, setErr] = useState<string | null>(null);
  const [showOriginal, setShowOriginal] = useState(false);

  const info = useMemo(() => {
    if (!detail) return null;
    const types = detail.messages.map((m) => m.type);
    const explained = types.includes("explanation");
    const transferTask = [...detail.messages].reverse().find((m) => m.type === "transfer_task");
    const transferAnswered = types.includes("transfer_answer");
    const phase: Phase = !explained ? "explain" : detail.pending_follow_up ? "followup" : "apply";
    return {
      phase, explanation: detail.messages.find((m) => m.type === "explanation")?.content ?? "",
      scenario: transferTask && !transferAnswered ? transferTask.content : null, transferAnswered,
    };
  }, [detail]);

  useEffect(() => { setText(""); setErr(null); }, [info?.phase, info?.scenario]);

  if (loading && !detail) return <Spinner />;
  if (error || !detail || !info) return <div className="error-box">{error}</div>;
  if (detail.status === "completed") return <Navigate to={`/teachback/${id}/feedback`} replace />;

  const run = async (label: string, fn: () => Promise<unknown>) => {
    setBusy(label); setErr(null);
    try { await fn(); await reload(); } catch (e) { setErr(errText(e)); } finally { setBusy(null); }
  };
  const finish = async () => { setBusy(t("Preparing your feedback…")); try { await api.complete(id); navigate(`/teachback/${id}/feedback`); } catch (e) { setErr(errText(e)); setBusy(null); } };
  const current = busy === t("Analysing your explanation…") ? 1 : info.phase === "explain" ? 0 : info.phase === "followup" ? 2 : 3;
  const standing = latestResults(detail);

  return (
    <div className="stack" style={{ gap: 0 }}>
      <Stepper current={current} />
      {err && <div className="error-box" role="alert" style={{ marginBottom: 16 }}>{err}</div>}

      {info.phase === "explain" && (
        <div className="grid cols-2-1">
          <div className="stack">
            <span className="eyebrow">{detail.concept_name}</span>
            <h1 className="h1">{detail.prompt}</h1>
            <label className="label" htmlFor="expl">{t("Your explanation")}</label>
            <textarea id="expl" className="input" style={{ minHeight: 260 }} value={text} onChange={(e) => setText(e.target.value)} disabled={!!busy}
              placeholder={t("A deadlock happens when two processes each hold a resource and wait for the other one to release theirs…")} />
            <div className="row between">
              <span className="caption">{t("{n} words", { n: words(text) })}</span>
              <button className="btn primary" disabled={!!busy || text.trim().length < 20}
                onClick={() => run(t("Analysing your explanation…"), () => api.explain(id, text.trim()))}>{t("Check my explanation")}</button>
            </div>
            {text.trim().length > 0 && text.trim().length < 20 && <p className="caption">{t("Write a little more, at least a sentence.")}</p>}
            {busy && <Spinner label={busy} />}
          </div>
          <aside className="card stack">
            <h3 className="h3">{t("House rules")}</h3>
            <ol className="body-sm stack" style={{ gap: 8, paddingLeft: 20, margin: 0 }}>
              <li>{t("No notes. We want your brain, not the slides.")}</li>
              <li>{t("Your own words beat textbook words.")}</li>
              <li>{t("Skipped a part? That's not a mistake. We only mark what you actually say.")}</li>
            </ol>
          </aside>
        </div>
      )}

      {info.phase === "followup" && detail.pending_follow_up && (
        <div className="grid cols-2-1">
          <div className="stack">
            <span className="eyebrow">{t("Question 1 of 1")}</span>
            <h1 className="h1">{t("One quick question about {name}", { name: detail.concept_name })}</h1>
            <div className="card pink"><p className="body-lg">{detail.pending_follow_up.question}</p></div>
            <label className="label" htmlFor="ans">{t("Your answer")}</label>
            <textarea id="ans" className="input" value={text} onChange={(e) => setText(e.target.value)} disabled={!!busy} />
            <div className="row between">
              <button className="btn" disabled={!!busy} onClick={() => run(t("Saving…"), () => api.followUp(id, { skipped: true }))}>{t("I'm not sure yet")}</button>
              <button className="btn primary" disabled={!!busy || !text.trim()} onClick={() => run(t("Checking your answer…"), () => api.followUp(id, { text: text.trim() }))}>{t("Send answer")}</button>
            </div>
            {busy && <Spinner label={busy} />}
          </div>
          <aside className="stack">
            <div className="card violet stack" style={{ gap: 8 }}><h3 className="h3" style={{ fontSize: 18 }}>{t("Why this question?")}</h3><p className="body-sm">{detail.pending_follow_up.why_asked}</p></div>
            <div className="card stack" style={{ gap: 8 }}>
              <h3 className="h3" style={{ fontSize: 18 }}>{t("Where you stand")}</h3>
              {standing.map((r) => <div key={r.concept_id} className="row between"><span className="body-sm">{r.concept_name}</span><StatusChip status={r.status} /></div>)}
            </div>
            <button className="link-btn" style={{ textAlign: "left" }} onClick={() => setShowOriginal(!showOriginal)}>{showOriginal ? t("Hide my original explanation") : t("Show my original explanation")}</button>
            {showOriginal && <div className="inset fade"><p className="body-sm">{info.explanation}</p></div>}
          </aside>
        </div>
      )}

      {info.phase === "apply" && (
        <div className="stack">
          <span className="eyebrow">{detail.concept_name}</span>
          {info.scenario ? (
            <>
              <h1 className="h1">{t("Use it for real")}</h1>
              <div className="card pink"><p className="body-lg">{info.scenario}</p></div>
              <label className="label" htmlFor="ta">{t("Your answer")}</label>
              <textarea id="ta" className="input" value={text} onChange={(e) => setText(e.target.value)} disabled={!!busy} />
              <div className="row between">
                <button className="btn" disabled={!!busy} onClick={finish}>{t("Skip and see feedback")}</button>
                <button className="btn primary" disabled={!!busy || !text.trim()} onClick={async () => { await run(t("Checking your answer…"), () => api.transferAnswer(id, text.trim())); }}>{t("Send answer")}</button>
              </div>
              {busy && <Spinner label={busy} />}
            </>
          ) : (
            <>
              <h1 className="h1">{t("Your explanation is checked.")}</h1>
              <p className="body-lg muted">{info.transferAnswered ? t("Nice, your answer is saved. Ready to see everything we found?") : t("Apply it to a new problem, or go straight to your feedback.")}</p>
              <div className="row">
                <button className="btn primary" disabled={!!busy} onClick={finish}>{t("See my feedback")}</button>
                {!info.transferAnswered && <button className="btn" disabled={!!busy} onClick={() => run(t("Writing a new scenario…"), () => api.transfer(id))}>{t("Try a new scenario")}</button>}
              </div>
              {busy && <Spinner label={busy} />}
              <div className="card stack" style={{ maxWidth: 520 }}>
                <h3 className="h3" style={{ fontSize: 18 }}>{t("Where you stand")}</h3>
                {standing.map((r) => <div key={r.concept_id} className="row between"><span className="body-sm">{r.concept_name}</span><StatusChip status={r.status} /></div>)}
              </div>
            </>
          )}
        </div>
      )}
      <p className="caption" style={{ marginTop: 32 }}><Link to="/teachback">{t("Pick a different concept")}</Link></p>
    </div>
  );
}
