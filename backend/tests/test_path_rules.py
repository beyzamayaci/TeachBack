from datetime import datetime, timedelta
from types import SimpleNamespace as NS

from app.modules.learning_path.path_rules import compute_path

NOW = datetime(2026, 12, 19, 12, 0, 0)


def concept(cid, name, difficulty=1):
    return NS(id=cid, name=name, difficulty=difficulty)


def state(status, days_ago=0, misconceptions=None):
    return NS(status=status, last_assessed_at=NOW - timedelta(days=days_ago), misconceptions=misconceptions)


def by_id(items):
    return {i.concept_id: i for i in items}


def test_chain_of_unstarted_concepts_unlocks_in_order():
    concepts = [concept(1, "A"), concept(2, "B"), concept(3, "C")]
    items = compute_path(concepts, [(1, 2, "prerequisite"), (2, 3, "prerequisite")], {}, set(), NOW)
    assert [i.concept_id for i in items] == [1, 2, 3] and [i.position for i in items] == [1, 2, 3]
    a, b, c = items
    assert (a.status, a.activity) == ("up_next", "teachback") and "building block of B" in a.reason
    assert b.status == "unlocks_later" and b.blocked_by == [1] and b.reason == "Needs A first."
    assert c.status == "later" and c.blocked_by == [2]  # its blocker is not up next yet


def test_mastering_a_prerequisite_unblocks_the_next_concept():
    concepts = [concept(1, "A"), concept(2, "B")]
    items = by_id(compute_path(concepts, [(1, 2, "prerequisite")], {1: state("mastered", 1)}, set(), NOW))
    assert items[1].status == "done" and items[1].activity is None and "correctly on 18 Dec" in items[1].reason
    assert items[2].status == "up_next" and items[2].blocked_by == []


def test_old_mastery_needs_a_recheck():
    items = by_id(compute_path([concept(1, "Paging")], [], {1: state("mastered", 9)}, set(), NOW))
    assert items[1].status == "re_check_due" and items[1].activity == "re_check" and items[1].reason == "Last assessed 9 days ago."
    assert by_id(compute_path([concept(1, "P")], [], {1: state("mastered", 7)}, set(), NOW))[1].status == "done"


def test_misconception_review_follow_up_and_priorities():
    concepts = [concept(1, "A"), concept(2, "B"), concept(3, "C"), concept(4, "D")]
    states = {
        1: state("misconception", 1, [{"statement": "old", "resolved": True}, {"statement": "starves the others", "resolved": False}]),
        2: state("needs_review", 1),
        3: state("not_started"),
    }
    items = by_id(compute_path(concepts, [], states, {3}, NOW))
    assert items[1].activity == "review" and 'mix-up: "starves the others"' in items[1].reason
    assert items[2].activity == "review" and "partly right" in items[2].reason
    assert items[3].activity == "follow_up" and items[3].status == "up_next"  # pending follow-up wins
    assert items[4].activity == "teachback"


def test_review_concepts_are_not_blocked_by_open_prerequisites():
    items = by_id(compute_path([concept(1, "A"), concept(2, "B")], [(1, 2, "prerequisite")], {2: state("needs_review")}, set(), NOW))
    assert items[2].status == "up_next" and items[2].activity == "review"


def test_only_prerequisite_edges_define_order_and_cycles_do_not_crash():
    concepts = [concept(1, "A", 2), concept(2, "B", 1)]
    # part_of edges are ignored for ordering: difficulty decides
    assert [i.concept_id for i in compute_path(concepts, [(1, 2, "part_of")], {}, set(), NOW)] == [2, 1]
    cyclic = compute_path(concepts, [(1, 2, "prerequisite"), (2, 1, "prerequisite")], {}, set(), NOW)
    assert sorted(i.concept_id for i in cyclic) == [1, 2]


def test_empty_course():
    assert compute_path([], [], {}, set(), NOW) == []
