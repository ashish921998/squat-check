"""Check that every key phrase in skill/criteria.yaml appears on the reference page it cites.

Usage: python scripts/verify_skill_citations.py [path/to/AI_Engineer_Hiring_Assignment.pdf]
Default PDF path: reference/AI_Engineer_Hiring_Assignment.pdf (not committed; copy it there).
Exit code 1 if any citation fails.
"""
import re
import sys
import unicodedata
from pathlib import Path

import pypdf
import yaml

ROOT = Path(__file__).resolve().parent.parent
PDF_OFFSET = 3  # reference page = PDF page - 3


def norm(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("­", "")
    text = re.sub(r"[‐-―−]", "-", text)
    text = re.sub(r"[‘’‛]", "'", text)
    text = re.sub(r"[“”]", '"', text)
    text = re.sub(r"-\s+", "-", text)          # words split at a line-break hyphen
    return re.sub(r"\s+", " ", text).lower().strip()


def citations(skill):
    for c in skill["criteria"]:
        for s in c["source"]:
            yield c["id"], s["page"], s["key_phrase"]
    for c in skill["not_assessable_from_side"]:
        yield c["id"], c["page"], c["key_phrase"]


def main():
    pdf = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "reference" / "AI_Engineer_Hiring_Assignment.pdf"
    pages = [norm(p.extract_text() or "") for p in pypdf.PdfReader(pdf).pages]
    skill = yaml.safe_load((ROOT / "skill" / "criteria.yaml").read_text())
    failures = 0
    for cid, page, phrase in citations(skill):
        text = pages[page + PDF_OFFSET - 1]
        ok = norm(phrase) in text
        found_on = [i + 1 - PDF_OFFSET for i, t in enumerate(pages) if norm(phrase) in t]
        print(f"{'ok  ' if ok else 'FAIL'} {cid:18s} p.{page:<3d} {phrase!r}" + ("" if ok else f"  (found on ref pages {found_on})"))
        failures += not ok
    print(f"\n{failures} failing citation(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
