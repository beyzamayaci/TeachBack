"""Pure functions that check and combine AI evaluation results.

The model output is treated as untrusted: quotes are checked against the student's real text,
findings without evidence are downgraded to `uncertain`, and `not_mentioned` is never counted as wrong.
"""
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.core.i18n import lang, t
from app.integrations.llm.schemas import CriterionInput, LLMConceptResult
from app.modules.teachback.schema import ConceptResult, EvidenceSpan, SourceRefOut

EVIDENCE_REQUIRED = {"correct", "partially_correct", "incorrect"}
EVALUATION_TYPES = ("evaluation", "follow_up_evaluation", "transfer_evaluation")
SOURCE_TYPE_BY_MESSAGE_TYPE = {
    "evaluation": "explanation",
    "follow_up_evaluation": "follow_up",
    "transfer_evaluation": "transfer",
}
DOWNGRADE_NOTE = "We could not tie this finding to your own words, so we are leaving it open."  # shown via t()


def locate_quote(quote: str, text: str) -> tuple[int, int] | None:
    """Finds the quote in the text (exact first, then ignoring case and whitespace differences)."""
    quote = quote.strip()
    if not quote:
        return None
    index = text.find(quote)
    if index >= 0:
        return index, index + len(quote)
    pattern = r"\s+".join(re.escape(part) for part in quote.split())
    match = re.search(pattern, text, flags=re.IGNORECASE)
    return match.span() if match else None


def sanitize_result(
    raw: LLMConceptResult,
    concept_name: str,
    texts: Sequence[tuple[str, bool]],
    source_lookup: dict[str, SourceRefOut],
    fallback_expected: str = "",
) -> ConceptResult:
    """Turns one raw model result into a checked ConceptResult.

    `texts` are the student texts the quote may come from, tried in order, each with a flag that says
    whether a character span is reported (only for the original explanation).
    """
    status = raw.status
    evidence: str | None = None
    span: EvidenceSpan | None = None
    reasoning = raw.reasoning.strip()

    if status != "not_mentioned" and raw.student_evidence:
        for text, with_span in texts:
            location = locate_quote(raw.student_evidence, text)
            if location:
                evidence = text[location[0] : location[1]]
                span = EvidenceSpan(start=location[0], end=location[1]) if with_span else None
                break

    confidence = raw.confidence
    if status in EVIDENCE_REQUIRED and evidence is None:
        status = "uncertain"  # no checked quote, no finding
        confidence = "low"
        reasoning = f"{reasoning} {t(DOWNGRADE_NOTE)}".strip()
    if status == "not_mentioned":
        confidence = "not_assessed"
    elif confidence == "not_assessed":
        confidence = "low"

    return ConceptResult(
        concept_id=raw.concept_id,
        concept_name=concept_name,
        status=status,
        student_evidence=evidence,
        evidence_span=span,
        expected_understanding=raw.expected_understanding.strip() or fallback_expected,
        reasoning=reasoning,
        source=source_lookup.get(raw.source_ref) if raw.source_ref else None,
        confidence=confidence,
        follow_up_needed=status == "uncertain",
    )


def reconcile_results(
    raw_results: Iterable[LLMConceptResult],
    criteria: Sequence[CriterionInput],
    texts: Sequence[tuple[str, bool]],
    source_lookup: dict[str, SourceRefOut],
) -> list[ConceptResult]:
    """Exactly one result per criterion, in criteria order. Unknown ids are dropped; a criterion that the
    model skipped gets an open placeholder (it is not 'not mentioned': nothing was assessed)."""
    by_id: dict[int, LLMConceptResult] = {}
    for raw in raw_results:
        by_id.setdefault(raw.concept_id, raw)
    results: list[ConceptResult] = []
    for criterion in criteria:
        raw = by_id.get(criterion.concept_id)
        if raw is None:
            results.append(
                ConceptResult(
                    concept_id=criterion.concept_id,
                    concept_name=criterion.name,
                    status="uncertain",
                    expected_understanding=criterion.description or "",
                    reasoning=t("The evaluation did not return a result for this concept."),
                    confidence="not_assessed",
                    follow_up_needed=False,
                )
            )
        else:
            results.append(
                sanitize_result(raw, criterion.name, texts, source_lookup, fallback_expected=criterion.description or "")
            )
    return results


def pick_follow_up_candidate(results: Sequence[ConceptResult]) -> ConceptResult | None:
    """The result to ask about: the first open (`uncertain`) finding that needs a follow-up."""
    for result in results:
        if result.status == "uncertain" and result.follow_up_needed:
            return result
    return None


def merge_latest(results: Iterable[ConceptResult]) -> dict[int, ConceptResult]:
    """Latest result per concept, in order of first appearance.

    A later result replaces an earlier one, except that `not_mentioned` never replaces anything and a vague
    (`uncertain`) result never erases an earlier result that had evidence.
    """
    latest: dict[int, ConceptResult] = {}
    for result in results:
        current = latest.get(result.concept_id)
        if current is not None:
            if result.status == "not_mentioned":
                continue
            if result.status == "uncertain" and current.status in EVIDENCE_REQUIRED:
                continue
        latest[result.concept_id] = result
    return latest


def parse_results(metadata: dict[str, Any] | None) -> list[ConceptResult]:
    if not metadata:
        return []
    return [ConceptResult.model_validate(item) for item in metadata.get("concept_results", [])]


def compute_overall_score(results: Iterable[ConceptResult]) -> float | None:
    """Mean of correct (1), partially_correct (0.5), incorrect (0) x 100. Open and unmentioned concepts are left out."""
    weights = {"correct": 1.0, "partially_correct": 0.5, "incorrect": 0.0}
    values = [weights[r.status] for r in results if r.status in weights]
    if not values:
        return None
    return round(sum(values) / len(values) * 100, 1)


def count_by_status(results: Iterable[ConceptResult]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for result in results:
        counts[result.status] = counts.get(result.status, 0) + 1
    return counts


def _noun(count: int, singular: str = "concept", plural: str = "concepts") -> str:
    return f"{count} {singular if count == 1 else plural}"


def build_summary(results: Sequence[ConceptResult]) -> str:
    """Plain, kind summary text built from the results (no AI call)."""
    counts = count_by_status(results)
    if lang() == "tr":
        parts = [
            ("correct", "You explained {c} correctly."), ("partially_correct", "{c} partly right."),
            ("incorrect", "{c} with a mix-up, shown with your own words."),
            ("uncertain", "We can't tell yet about {c}. That is an open question, not a wrong answer."),
            ("not_mentioned", "You didn't mention {c}. That isn't a mistake."),
        ]
        sentences = [t(text, c=counts[key]) for key, text in parts if counts.get(key)]
        return " ".join(sentences) or t("There is nothing to summarise yet.")
    sentences: list[str] = []
    if counts.get("correct"):
        sentences.append(f"You explained {_noun(counts['correct'])} correctly.")
    if counts.get("partially_correct"):
        n = counts["partially_correct"]
        sentences.append(f"{_noun(n).capitalize()} {'was' if n == 1 else 'were'} partly right.")
    if counts.get("incorrect"):
        n = counts["incorrect"]
        sentences.append(f"{_noun(n, 'concept has a mix-up', 'concepts have a mix-up').capitalize()}, shown with your own words.")
    if counts.get("uncertain"):
        sentences.append(f"We can't tell yet about {_noun(counts['uncertain'])}. That is an open question, not a wrong answer.")
    if counts.get("not_mentioned"):
        sentences.append(f"You didn't mention {_noun(counts['not_mentioned'])}. That isn't a mistake.")
    return " ".join(sentences) or "There is nothing to summarise yet."


@dataclass(frozen=True)
class Assessment:
    concept_id: int
    session_id: int
    assessed_at: datetime
    status: str
    student_evidence: str | None
    source_type: str  # explanation | follow_up | transfer
