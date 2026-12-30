"""Untimed HWPX editorial reference analysis. No source text in the report."""

import argparse
import json
import re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


def parse(paragraphs):
    result = []
    tag = None
    for p in paragraphs:
        s = p.strip()
        key = re.sub(r"[\s+]", "", s)
        if re.fullmatch(r"[가-힣]{1,12}\)", key):
            tag = key[:-1]
        elif s and tag and s not in ("//", "/"):
            if "상황" in tag or tag in ("의성", "옆말"):
                result.append((tag, s))
            tag = None
    return result


def extract(path):
    refs = []
    with ZipFile(path) as z:
        left = 24 * 1024**2
        for f in z.infolist():
            if not re.fullmatch(r"Contents/section\d+\.xml", f.filename):
                continue
            left -= f.file_size
            if left < 0:
                raise ValueError("Large HWPX")
            raw = z.read(f)
            if b"<!DOCTYPE" in raw.upper():
                raise ValueError("DTD")
            refs.extend(
                parse(
                    "".join(i.itertext())
                    for i in ET.fromstring(raw).iter()
                    if i.tag.endswith("}p")
                )
            )
    if not refs:
        raise ValueError("No supported role headings")
    return refs


def report(refs, generated):
    def norm(t):
        return re.sub(r"\W", "", t).lower()[:120]

    approved = [norm(text) for _, text in refs if norm(text)]
    drafts = [norm(r["text"]) for r in generated if norm(r["text"])]
    if not approved or not drafts:
        raise ValueError("Empty comparison")
    scores = [
        max(SequenceMatcher(None, t, r).ratio() for r in approved) for t in drafts
    ]
    return {
        "scope": "untimed-first-line",
        "referenceTypes": dict(Counter(k for k, _ in refs)),
        "references": len(approved),
        "drafts": len(drafts),
        "exactDrafts": scores.count(1),
        "bestSimilarityMean": round(sum(scores) / len(scores), 4),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for name in ("hwpx", "generated", "out"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    data = report(extract(a.hwpx), json.loads(a.generated.read_text()))
    with a.out.open("x") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
