import type { ConceptResult } from "../api/types";
import { ASSESSMENT, CONFIDENCE_LABEL, StatusChip } from "./Status";

/** The core feedback component: status, evidence in the student's own words, what we looked for, source. */
export default function ConceptResultCard({ result, marker }: { result: ConceptResult; marker?: number }) {
  const s = ASSESSMENT[result.status];
  const unconfirmed = result.status === "uncertain" || result.status === "not_mentioned";
  const confidence = result.confidence ? CONFIDENCE_LABEL[result.confidence] : null;
  const source = result.source ? `${result.source.material_title}${result.source.location ? ` · ${result.source.location}` : ""}` : null;
  return (
    <article className={`card${unconfirmed ? " dashed" : ""}`} style={{ borderRadius: 20 }}>
      <div className="stack" style={{ gap: 12 }}>
        <div className="row between">
          <h3 className="h3" style={{ fontSize: 20 }}>{result.concept_name}</h3>
          <StatusChip status={result.status} />
        </div>
        {result.reasoning && <p className="body-sm">{result.reasoning}</p>}
        <div>
          <p className="eyebrow" style={{ color: "var(--ink-muted)" }}>You wrote{marker ? ` (${marker})` : ""}</p>
          {result.student_evidence
            ? <p className="quote">“{result.student_evidence}”</p>
            : <p className="body-sm muted">{result.status === "not_mentioned"
                ? "You didn't cover this one. That's fine, it isn't marked wrong."
                : "No evidence in your explanation."}</p>}
        </div>
        {result.expected_understanding && (
          <div>
            <p className="eyebrow" style={{ color: "var(--ink-muted)" }}>What we looked for</p>
            <p className="body-sm">{result.expected_understanding}</p>
          </div>
        )}
        <p className="caption">
          {source ? `Source: ${source}` : "No source found in your materials"}
          {confidence && <> · Confidence (model estimate): {confidence}</>}
        </p>
        {result.status === "uncertain" && <p className="caption" style={{ color: s.fg }}>One follow-up question will settle this.</p>}
      </div>
    </article>
  );
}
