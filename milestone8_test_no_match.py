"""
Milestone 8 proof: the hard distance-threshold backstop actually prevents
an LLM call (and returns no sources) for a question the documents can't
possibly answer - not just that the model happens to comply when asked.
"""

import time

from rag import NO_MATCH_MESSAGE, answer_question

if __name__ == "__main__":
    relevant_question = "How much time off do staff receive each year?"
    irrelevant_question = "What's the weather like on Mars?"

    print(f"Relevant question: {relevant_question!r}")
    start = time.time()
    answer, chunks = answer_question(relevant_question)
    elapsed = time.time() - start
    print(f"  -> {len(chunks)} source(s), {elapsed:.1f}s, answer starts: {answer[:60]!r}")
    assert chunks, "expected sources for a genuinely answerable question"

    print(f"\nIrrelevant question: {irrelevant_question!r}")
    start = time.time()
    answer, chunks = answer_question(irrelevant_question)
    elapsed = time.time() - start
    print(f"  -> {len(chunks)} source(s), {elapsed:.1f}s, answer: {answer!r}")
    assert answer == NO_MATCH_MESSAGE, "expected the fixed no-match message"
    assert chunks == [], "expected no sources reported for a non-answer"
    assert elapsed < 5, f"expected an immediate return (no LLM call), took {elapsed:.1f}s"

    print("\nAll checks passed - hard threshold backstop fires correctly, without calling the LLM.")
