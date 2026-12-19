from app.integrations.llm.schemas import CriterionInput
from app.modules.teachback import evaluation as ev
from app.modules.teachback.schema import ConceptResult, SourceRefOut
from tests.fakes import result

TEXT = "A deadlock happens when two processes each hold a resource and wait for the other one."


def concept_result(concept_id, status, evidence="x"):
    return ConceptResult(concept_id=concept_id, concept_name=f"C{concept_id}", status=status, student_evidence=evidence)


def test_exact_and_fuzzy_quotes_are_located():
    assert ev.locate_quote("each hold a resource", TEXT) == (38, 58)
    assert ev.locate_quote("EACH   HOLD a  resource", TEXT) == (38, 58)
    assert ev.locate_quote("not in the text", TEXT) is None
    assert ev.locate_quote("   ", TEXT) is None


def test_sanitize_downgrades_every_evidence_required_status_without_a_quote():
    for status in ("correct", "partially_correct", "incorrect"):
        cleaned = ev.sanitize_result(result(1, status, "invented"), "C", [(TEXT, True)], {})
        assert cleaned.status == "uncertain" and cleaned.follow_up_needed and cleaned.confidence == "low"
        assert ev.DOWNGRADE_NOTE in cleaned.reasoning


def test_sanitize_keeps_uncertain_and_clears_evidence_for_not_mentioned():
    uncertain = ev.sanitize_result(result(1, "uncertain", "each hold a resource", confidence="low"), "C", [(TEXT, True)], {})
    assert uncertain.status == "uncertain" and uncertain.student_evidence == "each hold a resource"
    not_mentioned = ev.sanitize_result(result(1, "not_mentioned", "each hold a resource"), "C", [(TEXT, True)], {})
    assert not_mentioned.student_evidence is None and not_mentioned.confidence == "not_assessed"
    assert not_mentioned.follow_up_needed is False


def test_span_only_for_the_original_explanation_and_sources_are_looked_up():
    answer = "a held resource can be taken away"
    cleaned = ev.sanitize_result(
        result(1, "correct", "resource can be taken", source_ref="S2"),
        "C",
        [(answer, False), (TEXT, True)],
        {"S2": SourceRefOut(material_id=3, material_title="L7", location="slide 7")},
    )
    assert cleaned.evidence_span is None and cleaned.source.location == "slide 7"
    from_explanation = ev.sanitize_result(result(1, "correct", "each hold a resource"), "C", [(answer, False), (TEXT, True)], {})
    assert from_explanation.evidence_span.start == 38
    assert ev.sanitize_result(result(1, "correct", "x" * 5, source_ref="S99"), "C", [(TEXT, True)], {}).source is None


def test_confidence_not_assessed_is_only_for_not_mentioned():
    cleaned = ev.sanitize_result(result(1, "correct", "each hold a resource", confidence="not_assessed"), "C", [(TEXT, True)], {})
    assert cleaned.confidence == "low"


def test_reconcile_orders_by_criteria_and_fills_gaps():
    criteria = [CriterionInput(concept_id=i, name=f"C{i}", description=f"d{i}") for i in (1, 2, 3)]
    raw = [result(3, "correct", "each hold a resource"), result(1, "not_mentioned"), result(1, "correct", "each hold"), result(99, "correct", "x")]
    out = ev.reconcile_results(raw, criteria, [(TEXT, True)], {})
    assert [r.concept_id for r in out] == [1, 2, 3]
    assert out[0].status == "not_mentioned"  # first answer for an id wins
    assert out[1].status == "uncertain" and out[1].confidence == "not_assessed" and out[1].expected_understanding == "d2"
    assert out[2].status == "correct"


def test_merge_latest_rules():
    merged = ev.merge_latest(
        [
            concept_result(1, "uncertain"),
            concept_result(1, "correct"),  # later evidence replaces an open question
            concept_result(2, "correct"),
            concept_result(2, "uncertain"),  # vague later result does not erase earlier evidence
            concept_result(3, "incorrect"),
            concept_result(3, "not_mentioned", None),  # absence never replaces anything
            concept_result(4, "partially_correct"),
            concept_result(4, "correct"),
        ]
    )
    assert {k: v.status for k, v in merged.items()} == {1: "correct", 2: "correct", 3: "incorrect", 4: "correct"}
    assert list(merged) == [1, 2, 3, 4]


def test_pick_follow_up_candidate_takes_first_open_finding():
    results = [concept_result(1, "correct"), concept_result(2, "uncertain"), concept_result(3, "uncertain")]
    results[1].follow_up_needed = results[2].follow_up_needed = True
    assert ev.pick_follow_up_candidate(results).concept_id == 2
    assert ev.pick_follow_up_candidate([concept_result(1, "correct")]) is None


def test_overall_score_and_summary():
    results = [
        concept_result(1, "correct"), concept_result(2, "partially_correct"), concept_result(3, "incorrect"),
        concept_result(4, "uncertain"), concept_result(5, "not_mentioned"),
    ]
    assert ev.compute_overall_score(results) == 50.0
    assert ev.compute_overall_score([concept_result(1, "uncertain"), concept_result(2, "not_mentioned")]) is None
    summary = ev.build_summary(results)
    assert "You explained 1 concept correctly." in summary and "partly right" in summary
    assert "mix-up" in summary and "not a wrong answer" in summary and "That isn't a mistake." in summary
    assert ev.build_summary([]) == "There is nothing to summarise yet."
    assert "1 concept was partly right" in ev.build_summary([concept_result(1, "partially_correct")]).replace("Concept", "concept")
