import { useMemo } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api/client";
import type { ConceptResult } from "../api/types";
import { errText, useLoad } from "../hooks";
import ConceptResultCard from "../components/ConceptResultCard";
import { useT } from "../i18n";
import { ASSESSMENT, Spinner } from "../components/Status";
import { useState } from "react";

/** The student's original text, unchanged, with each real quote highlighted and numbered. */
function Annotated({ text, results }: { text: string; results: ConceptResult[] }) {
  const spans = results
    .filter((r) => r.evidence_span && r.student_evidence)
    .sort((a, b) => a.evidence_span!.start - b.evidence_span!.start)
    .reduce<ConceptResult[]>((kept, r) => (kept.length && r.evidence_span!.start < kept[kept.length - 1].evidence_span!.end ? kept : [...kept, r]), []);
  const parts: React.ReactNode[] = []; let at = 0;
  spans.forEach((r, i) => {
    const { start, end } = r.evidence_span!;
    parts.push(text.slice(at, start));
    const look = ASSESSMENT[r.status];
    parts.push(<mark key={i} className="ev" style={{ background: look.bg }}>{text.slice(start, end)}<sup>{i + 1}</sup></mark>);
    at = end;
  });
  parts.push(text.slice(at));
  return <p className="body" style={{ whiteSpace: "pre-wrap" }}>{parts}</p>;
}

export default function Feedback() {
  const t = useT();
  const id = Number(useParams().id);
  const navigate = useNavigate();
  const { data, error, loading } = useLoad(async () => {
    try { return await api.feedback(id); } catch { return api.complete(id); }
  }, [id]);
  const [err, setErr] = useState<string | null>(null);

  const all = useMemo(() => (data ? [...data.confirmed, ...data.not_confirmed] : []), [data]);
  if (loading) return <Spinner label={t("Loading your feedback…")} />;
  if (error || !data) return <div className="error-box">{error}</div>;

  const markerOf = (r: ConceptResult) => {
    const withSpan = all.filter((x) => x.evidence_span && x.student_evidence).sort((a, b) => a.evidence_span!.start - b.evidence_span!.start);
    const i = withSpan.indexOf(r); return i >= 0 ? i + 1 : undefined;
  };
  const act = async (type: string, conceptId?: number | null) => {
    try {
      if (type === "follow_up") return navigate(`/teachback/${id}`);
      const session = await api.session(id);
      const target = conceptId ?? session.concept_id;
      const s = await api.startSession(session.course_id, target); navigate(`/teachback/${s.id}`);
    } catch (e) { setErr(errText(e)); }
  };

  return (
    <div className="stack-lg" style={{ gap: 32 }}>
      <div className="row between" style={{ alignItems: "flex-start" }}>
        <div className="stack" style={{ gap: 8 }}>
          <span className="chip yellow" style={{ alignSelf: "flex-start" }}>{data.concept_name}</span>
          <h1 className="h1">{t("Here's what we found")}</h1>
          <p className="body-lg muted">{data.summary_feedback}</p>
        </div>
        {data.overall_score !== null && (
          <div className="card sm" style={{ background: "var(--yellow)", textAlign: "center" }}>
            <p className="stat">{Math.round(data.overall_score)}%</p><p className="caption" style={{ color: "var(--ink)" }}>{t("of what you wrote, confirmed")}</p>
          </div>
        )}
      </div>
      {err && <div className="error-box" role="alert">{err}</div>}

      <div className="grid cols-2-1">
        <div className="stack-lg" style={{ gap: 32 }}>
          <section className="stack">
            <h2 className="h3">{t("Confirmed")}</h2><p className="caption">{t("Backed by what you wrote.")}</p>
            {data.confirmed.length === 0 && <div className="card dashed"><p className="body-sm">{t("Nothing confirmed yet.")}</p></div>}
            {data.confirmed.map((r) => <ConceptResultCard key={r.concept_id} result={r} marker={markerOf(r)} />)}
          </section>
          <section className="stack">
            <h2 className="h3">{t("Not confirmed yet")}</h2><p className="caption">{t("These are open questions, not wrong answers.")}</p>
            {data.not_confirmed.length === 0 && <div className="card dashed"><p className="body-sm">{t("Everything was covered.")}</p></div>}
            {data.not_confirmed.map((r) => <ConceptResultCard key={r.concept_id} result={r} marker={markerOf(r)} />)}
          </section>
        </div>
        <aside className="stack" style={{ position: "sticky", top: 88 }}>
          <div className="card stack">
            <h3 className="h3">{t("What you wrote")}</h3>
            <Annotated text={data.original_explanation} results={all} />
            <p className="caption">{t("Your original words, unchanged. Numbers match the cards.")}</p>
          </div>
          <div className="plum on-plum stack" style={{ padding: 24, gap: 12, borderRadius: 20 }}>
            <h3 className="h3">{t("Your next {n} moves", { n: data.next_moves.length })}</h3>
            {data.next_moves.map((m, i) => (
              <button key={i} className="inset row" onClick={() => act(m.type, m.concept_id)}
                style={{ flexWrap: "nowrap", textAlign: "left", cursor: "pointer", border: 0, width: "100%", color: "var(--ink)" }}>
                <span className="rank">{i + 1}</span><span><b>{m.label}</b><br /><span className="body-sm muted">{m.why}</span></span>
              </button>
            ))}
            <Link to="/app" className="btn primary on-plum">{t("Back to home")}</Link>
          </div>
        </aside>
      </div>
    </div>
  );
}
