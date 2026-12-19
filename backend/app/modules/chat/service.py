"""Grounded course assistant: retrieve course material first, then answer only from it."""
from app.core.i18n import detect_lang, lang, t
from app.integrations.llm.base import LLMClient
from app.integrations.llm.schemas import SourceChunkInput
from app.modules.chat.schema import AskResponse, SourceOut
from app.modules.course.model import Course
from app.modules.knowledge_graph.model import Concept
from app.modules.knowledge_graph.repository import ConceptRepository
from app.modules.material.retrieval import RetrievalService, ScoredChunk

NOT_COVERED_TEXT = (
    "This is not covered in your materials, so I won't guess. "
    "You could check other chapters or ask your instructor."
)
UNRELATED_TEXT = (
    "This question looks unrelated to your course materials, so I can't answer it here. "
    "Try asking about a topic from your materials."
)
TOP_K = 5
EXCERPT_CHARS = 300
MAX_RELATED = 5


class AssistantService:
    def __init__(self, retrieval: RetrievalService, concepts: ConceptRepository, llm: LLMClient) -> None:
        self.retrieval = retrieval
        self.concepts = concepts
        self.llm = llm

    def ask(self, course: Course, question: str) -> AskResponse:
        hits = self.retrieval.search(course.id, question, top_k=TOP_K)
        related = self._related_concepts(course.id, question, hits)
        related_ids = [c.id for c in related]

        if not hits:  # nothing in the materials matches: do not even ask the model
            return AskResponse(
                answerable=False, answer=t(UNRELATED_TEXT, detect_lang(question, lang())), sources=[], related_concept_ids=related_ids,
                suggested_concept_id=None,
            )

        inputs = [
            SourceChunkInput(
                ref=f"S{i}", title=hit.chunk.material_title, location=hit.chunk.location, text=hit.chunk.text
            )
            for i, hit in enumerate(hits, start=1)
        ]
        result = self.llm.answer_question(question, inputs)

        by_ref = {inp.ref: hit for inp, hit in zip(inputs, hits)}
        used: list[ScoredChunk] = []
        for ref in result.used_source_refs:
            hit = by_ref.get(ref)
            if hit is not None and hit not in used:
                used.append(hit)

        if result.answerable and not used:
            # An answer that cites no valid source is not grounded, so it is not shown as an answer.
            return AskResponse(
                answerable=False, answer=t(NOT_COVERED_TEXT, detect_lang(question, lang())), sources=[], related_concept_ids=related_ids,
                suggested_concept_id=None,
            )

        sources = [
            SourceOut(
                index=i,
                material_id=hit.chunk.material_id,
                material_title=hit.chunk.material_title,
                location=hit.chunk.location,
                excerpt=hit.chunk.text[:EXCERPT_CHARS],
            )
            for i, hit in enumerate(used if result.answerable else [], start=1)
        ]
        return AskResponse(
            answerable=result.answerable,
            answer=result.answer,
            sources=sources,
            related_concept_ids=related_ids,
            suggested_concept_id=related_ids[0] if result.answerable and related_ids else None,
        )

    def _related_concepts(self, course_id: int, question: str, hits: list[ScoredChunk]) -> list[Concept]:
        """Concepts named in the question first, then concepts named in the retrieved passages."""
        question_text = question.casefold()
        passage_text = " ".join(h.chunk.text for h in hits).casefold()
        concepts = self.concepts.list_by_course(course_id)
        in_question = [c for c in concepts if c.name.casefold() in question_text]
        in_passages = [c for c in concepts if c not in in_question and c.name.casefold() in passage_text]
        return (in_question + in_passages)[:MAX_RELATED]
