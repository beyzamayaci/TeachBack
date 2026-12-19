from app.modules.material.retrieval import BM25Index, split_into_chunks

TEXT = (
    "[[slide 6]]\nDeadlock needs mutual exclusion and hold and wait.\n\n"
    "[[slide 15]]\nThe Banker algorithm checks whether a request leaves the system in a safe state.\n"
    "Unrelated line about paging and page tables."
)


def test_chunks_keep_slide_locations():
    chunks = split_into_chunks(1, "Lecture 7", TEXT)
    assert {c.location for c in chunks} == {"slide 6", "slide 15"}
    assert all(c.material_id == 1 and c.material_title == "Lecture 7" for c in chunks)


def test_long_text_is_split_into_bounded_chunks():
    long_text = "[[page 1]]\n" + "\n".join(f"Line number {i} about scheduling policies." for i in range(200))
    chunks = split_into_chunks(1, "Book", long_text, max_chars=500)
    assert len(chunks) > 5 and all(len(c.text) <= 500 and c.location == "page 1" for c in chunks)


def test_bm25_ranks_relevant_chunk_first_and_ignores_irrelevant_questions():
    index = BM25Index(split_into_chunks(1, "L", TEXT))
    hits = index.search("What does the Banker algorithm check?")
    assert hits and hits[0].chunk.location == "slide 15"
    # a question made only of stop words or unknown words finds nothing
    assert index.search("What is the capital of France?") == []
    assert index.search("") == []
    assert BM25Index([]).search("anything") == []
