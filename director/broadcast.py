"""Offline speech review, measured against time-bounded reference windows."""

import argparse
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np


def normalize(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFC", text).casefold()
        if c.isalnum() or c == "�"
    )


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, c in enumerate(a, 1):
        prev, row = row, [i]
        for j, d in enumerate(b, 1):
            row.append(min(prev[j] + 1, row[-1] + 1, prev[j - 1] + (c != d)))
    return row[-1]


def evaluate(words, windows, policy=None):
    """Assign each token to one window by midpoint. Missing speech counts as deletions."""
    details = []
    last = 0
    for w in sorted(windows, key=lambda x: x["start"]):
        a, b = w["start"], w["end"]
        target = normalize(w["text"])
        if not target or not last <= a < b:
            raise ValueError("Invalid reference interval")
        last = b
        raw = "".join(t for s, e, t, *_ in words if a <= (s + e) / 2 < b)
        corrected = correct(raw, policy or {})
        details.append(
            {
                "start": a,
                "end": b,
                "n": len(target),
                "raw": distance(target, normalize(raw)),
                "edited": distance(target, normalize(corrected)),
            }
        )
    n = sum(d["n"] for d in details)
    if not n:
        raise ValueError("No reference")
    return dict(
        characters=n,
        windows=details,
        **{
            key + "CER": round(sum(d[key] for d in details) / n, 5)
            for key in ["raw", "edited"]
        },
    )


def learn(before, approved, policy):
    """One vote per approved cue. Persist only approved whole phrases locally."""
    from production import validate_edit

    validate_edit(before, approved)
    for a, b in zip(before, approved):
        x, y = a["text"].strip(), b["text"].strip()
        if not x or not y or len(x) > 80 or len(y) > 80:
            continue
        choices = policy.setdefault("phrases", {}).setdefault(x, {})
        choices[y] = choices.get(y, 0) + 1
        key = a["kind"]
        styles = policy.setdefault("styles", {}).setdefault(key, {})
        style = str(b["design"])
        if style in "12345" and len(style) == 1:
            styles[style] = styles.get(style, 0) + 1
    return policy


def correct(text, policy):
    s = unicodedata.normalize("NFC", text.strip())
    votes = policy.get("phrases", {}).get(s, {})
    if len(votes) == 1 and min(votes.values()) >= 2:
        s = next(iter(votes))
    s = re.sub(
        r"(?<=[가-힣])\s+(인가요|이에요|예요|입니다|이었어요|였어요)(?=[.?!…,\s]|$)",
        r"\1",
        s,
    )
    s = re.sub(r"([할갈볼될올줄])수(있|없)", r"\1 수 \2", s)
    return re.sub(r"\s+([?!.,…])", r"\1", s)


def feature(x):
    """Small spectral descriptor for anonymous turn suggestions."""
    if len(x) < 6400:
        return None
    frames = x[: len(x) // 400 * 400].reshape(-1, 400)
    levels = np.sqrt(np.mean(frames**2, axis=1))
    active = frames[levels > max(0.003, np.percentile(levels, 75) * 0.45)]
    if len(active) < 10:
        return None
    spec = (
        np.abs(np.fft.rfft(active * np.hanning(400)))[:, 2:152]
        .reshape(len(active), 30, 5)
        .sum(2)
    )
    vector = np.median(np.log(spec + 1e-6), axis=0)
    vector -= vector.mean()
    return vector / max(1e-8, np.linalg.norm(vector))


def turns(rows, voice, fps, roster=None):
    """Names are time-coded editorial annotations, never inferred from voice identity."""
    groups = []
    labels = []
    for r in rows:
        start, end = r["start"] / fps, r["end"] / fps
        x = feature(voice[round(start * 16000) : round(end * 16000)])
        group = None
        if x is not None:
            scores = [float(np.dot(x, y)) for y in groups]
            if scores and max(scores) > 0.965:
                group = int(np.argmax(scores))
            elif len(groups) < 12:
                group = len(groups)
                groups.append(x)
        names = {
            z["name"]
            for z in roster or []
            if min(z["end"], end) > max(z["start"], start)
        }
        label = (
            next(iter(names))
            if len(names) == 1
            else "겹침"
            if names
            else f"S{group + 1:02}"
            if group is not None
            else "?"
        )
        labels.append(
            {
                "frame": r["start"],
                "speaker": label,
                "confirmed": len(names) == 1,
                "overlap": len(names) > 1,
            }
        )
    return labels


def propose(rows, samples, labels, fps, policy):
    results = []
    for i, (row, label) in enumerate(zip(rows, labels, strict=True)):
        a, b = row["start"] / fps, row["end"] / fps
        segment = [s for s in samples if a <= s["t"] < b]
        multi = any(len(s["faces"]) >= 2 for s in segment)
        mouth = max((s["mouth"] for s in segment), default=0)
        answer = (
            i > 0
            and "?" in rows[i - 1]["text"]
            and label["speaker"] != labels[i - 1]["speaker"]
        )
        role = (
            "reply"
            if answer
            else "group"
            if multi
            else "reaction"
            if segment and mouth > 0.04
            else row["kind"]
        )
        proposal = {
            "reply": "그 대답은?",
            "group": "서로 다른 반응",
            "reaction": "뜻밖의 한마디",
            "question": "과연?",
        }.get(role, "")
        votes = Counter(policy.get("styles", {}).get(row["kind"], {}))
        base = int(row.get("design") or 1)
        suggested = (
            int(votes.most_common(1)[0][0])
            if votes and max(votes.values()) >= 3
            else {"reply": 2, "group": 4, "reaction": 3, "question": 5}.get(role, base)
        )
        results.append(
            {
                **label,
                "role": role,
                "situation": proposal,
                "style": suggested,
                "sampleCount": len(segment),
                "reviewOnly": True,
            }
        )
    return results


def apply(rows, policy):
    audit = []
    for r in rows:
        raw = r["text"]
        text = correct(raw, policy)
        if raw != text:
            audit.append({"frame": r["start"], "before": raw, "after": text})
            r["text"] = text
            r["check"] = (r.get("check", "") + " revised").strip()
    return audit


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("words", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--policy", type=Path)
    a = parser.parse_args()
    print(
        json.dumps(
            evaluate(
                json.loads(a.words.read_text()),
                json.loads(a.reference.read_text()),
                json.loads(a.policy.read_text()) if a.policy else {},
            )
        )
    )
