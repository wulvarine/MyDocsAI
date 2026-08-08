"""
Milestone 7 proof: exercise both paths for real, not simulated.

- sample.md is small - should take the single_pass path.
- long_events.md is deliberately over SHORT_DOC_MAX_CHARS - should take
  the map_reduce path, actually splitting, mapping, and reducing.
"""

from pathlib import Path

from summarize import run_task

SAMPLES_DIR = Path(__file__).parent / "sample_docs"

if __name__ == "__main__":
    print("=" * 60)
    print("Short-doc path: sample.md")
    print("=" * 60)
    result = run_task(SAMPLES_DIR / "sample.md", "Summarize this document in 2 sentences.")
    print(f"mode={result['mode']}, chunks_processed={result['chunks_processed']}")
    print(f"\n{result['result']}\n")

    print("=" * 60)
    print("Long-doc path: long_events.md")
    print("=" * 60)
    result = run_task(SAMPLES_DIR / "long_events.md", "List every event mentioned, with its date.")
    print(f"mode={result['mode']}, chunks_processed={result['chunks_processed']}")
    print(f"\n{result['result']}")
