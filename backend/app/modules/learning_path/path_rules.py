"""Learning path rules as one pure function (no database, no AI), so the reasons always match the data.

Order of the rules for each concept (see the API spec):
  1 pending follow-up question          -> up_next / follow_up
  2 state misconception                 -> up_next / review
  3 state needs_review                  -> up_next / review
  4 mastered, assessed long ago         -> re_check_due / re_check
  5 mastered, assessed recently         -> done
  6 not started, prerequisites mastered -> up_next / teachback
  7 not started, a prerequisite open    -> unlocks_later (if every open prerequisite is up_next) or later

An `uncertain` result never creates a gap: it only shows up through rule 1.
"""
from collections.abc import Iterable, Sequence
from datetime import datetime
from typing import Any

from app.modules.knowledge_graph.graph_utils import build_prerequisite_graph, prerequisite_order
from app.modules.learning_path.schema import PathItem

RECHECK_AFTER_DAYS = 7


def _last_misconception(state: Any) -> str | None:
    for item in reversed(state.misconceptions or []):
        if not item.get("resolved"):
            return item.get("statement")
    return None


def _names(ids: Iterable[int], names: dict[int, str], limit: int = 3) -> str:
    return ", ".join(names[i] for i in list(ids)[:limit])


def compute_path(
    concepts: Sequence[Any],  # needs .id .name .difficulty
    edges: Iterable[tuple[int, int, str]],
    states: dict[int, Any],  # needs .status .last_assessed_at .misconceptions
    pending_concept_ids: set[int],
    now: datetime,
    recheck_after_days: int = RECHECK_AFTER_DAYS,
) -> list[PathItem]:
    names = {c.id: c.name for c in concepts}
    graph = build_prerequisite_graph(edges, names.keys())
    order = prerequisite_order(graph, {c.id: c.difficulty for c in concepts})

    def mastered(concept_id: int) -> bool:
        state = states.get(concept_id)
        return state is not None and state.status == "mastered"

    classified: dict[int, tuple[str, str | None, str, list[int]]] = {}
    for concept_id in order:
        name = names[concept_id]
        state = states.get(concept_id)
        status = state.status if state else "not_started"
        blocked_by: list[int] = []
        if concept_id in pending_concept_ids:
            result = ("up_next", "follow_up", f"One question will settle what we couldn't tell yet about {name}.")
        elif status == "misconception":
            quote = _last_misconception(state)
            detail = f': "{quote}"' if quote else "."
            result = ("up_next", "review", f"Your explanation of {name} contained a mix-up{detail}")
        elif status == "needs_review":
            result = ("up_next", "review", f"Your explanation of {name} was partly right and is worth a second look.")
        elif status == "mastered":
            days = max((now - state.last_assessed_at).days, 0)
            if days > recheck_after_days:
                result = ("re_check_due", "re_check", f"Last assessed {days} days ago.")
            else:
                when = f"{state.last_assessed_at.day} {state.last_assessed_at.strftime('%b')}"
                result = ("done", None, f"You explained this correctly on {when}.")
        else:  # not started
            open_prerequisites = [p for p in graph.predecessors(concept_id) if not mastered(p)]
            if not open_prerequisites:
                dependents = list(graph.successors(concept_id))
                if dependents:
                    reason = f"It is a building block of {_names(dependents[:2], names)}, and you haven't explained it yet."
                else:
                    reason = "You haven't explained it yet."
                result = ("up_next", "teachback", reason)
            else:
                blocked_by = open_prerequisites
                all_next = all(classified.get(p, ("later",))[0] == "up_next" for p in open_prerequisites)
                result = (
                    "unlocks_later" if all_next else "later",
                    "teachback",
                    f"Needs {_names(open_prerequisites, names)} first.",
                )
        classified[concept_id] = (*result, blocked_by)

    return [
        PathItem(
            position=position,
            concept_id=concept_id,
            name=names[concept_id],
            status=classified[concept_id][0],
            activity=classified[concept_id][1],
            reason=classified[concept_id][2],
            blocked_by=classified[concept_id][3],
        )
        for position, concept_id in enumerate(order, start=1)
    ]
