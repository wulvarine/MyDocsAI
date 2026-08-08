"""
Milestone 2: run every parser over its sample file and print the result,
so we can eyeball that each format is parsed into sane text blocks with
correct locators.
"""

from pathlib import Path

from parsers import parse_document

SAMPLES_DIR = Path(__file__).parent / "sample_docs"

if __name__ == "__main__":
    for filename in ["sample.txt", "sample.md", "sample.html", "sample.docx", "sample.pdf"]:
        path = SAMPLES_DIR / filename
        parsed = parse_document(path)
        print(f"\n{'=' * 60}\n{filename}  (format={parsed.format}, {len(parsed.blocks)} block(s))\n{'=' * 60}")
        for block in parsed.blocks:
            locator_label = f"[{block.locator}]" if block.locator else "[no locator]"
            print(f"\n{locator_label}\n{block.text}")
