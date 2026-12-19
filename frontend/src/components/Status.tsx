import type { ReactNode } from "react";
import type { AssessmentStatus, ConceptState, Confidence, PathStatus } from "../api/types";
import { useT } from "../i18n";
import { CheckIcon, DashIcon, HalfIcon, HelpIcon, XIcon } from "./Icons";

interface Look { label: string; bg: string; fg: string; dashed?: boolean; icon: ReactNode }
export const ASSESSMENT: Record<AssessmentStatus, Look> = {
  correct: { label: "Correct", bg: "#D4F5A0", fg: "#1D4A0B", icon: <CheckIcon /> },
  partially_correct: { label: "Partly right", bg: "#FFE9A8", fg: "#6B4200", icon: <HalfIcon /> },
  incorrect: { label: "Mix-up", bg: "#FFD3CD", fg: "#8E1F14", icon: <XIcon /> },
  uncertain: { label: "Can't tell yet", bg: "#E6E9F8", fg: "#33408F", dashed: true, icon: <HelpIcon /> },
  not_mentioned: { label: "Not mentioned", bg: "#ECEAF3", fg: "#3B3350", dashed: true, icon: <DashIcon /> },
};

/** Always icon + label + colour: status never relies on colour alone. */
export function StatusChip({ status }: { status: AssessmentStatus }) {
  const t = useT();
  const s = ASSESSMENT[status];
  return (
    <span className={`status${s.dashed ? " dashed" : ""}`} style={{ background: s.bg, color: s.fg }}>
      {s.icon}{t(s.label)}
    </span>
  );
}

/** Concept state kept by the server (mastered / needs_review / misconception / not_started). */
const STATE_TO_STATUS: Record<ConceptState, AssessmentStatus | null> = {
  mastered: "correct", needs_review: "partially_correct", misconception: "incorrect", not_started: null,
};
export function StateChip({ state }: { state: ConceptState }) {
  const t = useT();
  const status = STATE_TO_STATUS[state];
  if (status) return <StatusChip status={status} />;
  return <span className="status dashed" style={{ background: "#ECEAF3", color: "#3B3350" }}><DashIcon />{t("Not explained yet")}</span>;
}

export const CONFIDENCE_LABEL: Record<Confidence, string> = {
  high: "High", medium: "Medium", low: "Low", not_assessed: "Not assessed",
};

export const PATH_LABEL: Record<PathStatus, string> = {
  done: "Done", up_next: "Up next", unlocks_later: "Unlocks later", later: "Later", re_check_due: "Re-check due",
};

/** Stacked course bar. Always shipped with a text legend. */
export function CourseBar({ counts, total }: { counts: { mastered?: number; needs_review?: number; misconception?: number; not_started?: number }; total: number }) {
  const t = useT();
  const m = counts.mastered ?? 0, n = counts.needs_review ?? 0, x = counts.misconception ?? 0;
  const rest = Math.max(total - m - n - x, 0);
  const pct = (v: number) => (total ? `${(v / total) * 100}%` : "0%");
  return (
    <div className="stack" style={{ gap: 8 }}>
      <div className="bar" role="img" aria-label={t("{m} correct · {n} partly right · {x} mix-up · {rest} not yet explained", { m, n, x, rest })}>
        <span style={{ width: pct(m), background: "var(--bar-correct)" }} />
        <span style={{ width: pct(n), background: "var(--bar-partial)" }} />
        <span style={{ width: pct(x), background: "var(--bar-incorrect)" }} />
      </div>
      <p className="legend">
        {total === 0 ? t("No concepts yet.") : t("{m} correct · {n} partly right · {x} mix-up · {rest} not yet explained", { m, n, x, rest })}
      </p>
    </div>
  );
}

export function Spinner({ label }: { label?: string }) {
  return <span className="row" role="status"><span className="spinner" />{label && <span className="muted">{label}</span>}</span>;
}
