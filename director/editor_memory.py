"""Private editorial evidence. Suggestions never insert audio or approve text."""

import re
import subprocess
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from statistics import median

import project_memory as pm
import scene_memory as sm


def family(asset):
    for tag, pattern in (
        ("impact", "두웅|쿵|빠밤|느낌표|충격|impact|boom"),
        ("sweep", "휘익|휙|쉬릭|whoosh|swoosh"),
        ("comic", "코믹|ㅋㅋ|awkward|난감|당황|웃음|comic"),
        ("surprise", "놀라|놀람|깜짝"),
        ("caption", "노멀|설명|말풍선|자막"),
        ("bell", "딩|띵|chime|bell|알림음|또롱|뿅"),
        ("tap", "키보드|타닥|따닥|딱"),
        ("page", "책 넘기|책 넘기는"),
        ("drop", "물방울"),
    ):
        if re.search(pattern, asset, re.IGNORECASE):
            return tag
    return "unknown"


def learn(episodes):
    groups = defaultdict(list)
    for episode, (rows, sounds) in episodes.items():
        hits = pm.pair(rows, sounds)
        for i, r in enumerate(rows):
            q = hits.get(i)
            groups[pm.feature(r["text"])].append(
                (
                    episode,
                    (family(q["asset"]), q["at"] - r["at"], pm.level(q)) if q else None,
                )
            )
    model = {}
    for key, items in groups.items():
        hits = [q for _, q in items if q]
        tag, count = (
            Counter(q[0] for q in hits).most_common(1)[0] if hits else ("unknown", 0)
        )
        offsets = [q[1] for q in hits if q[0] == tag]
        levels = [q[2] for q in hits if q[0] == tag and q[2] is not None]
        model[key] = {
            "n": len(items),
            "hits": len(hits),
            "family": tag,
            "count": count,
            "episodes": len({e for e, q in items if q and q[0] == tag}),
            "offset": median(offsets) if offsets else None,
            "raw_volume": median(levels) if len(levels) >= 3 else None,
        }
    return model


def advise(model, text, scene, mixed):
    g = model.get(pm.feature(text), {})
    reasons = [k for k in ("speech", "uncertain", "sensitive") if scene[k]]
    if mixed:
        reasons.append("mixed")
    if (
        g.get("episodes", 0) < 2
        or g["count"] < 3
        or g["family"] == "unknown"
        or g["count"] * 2 < g["hits"]
        or g["hits"] * 5 < g["n"]
    ):
        reasons.append("weak evidence")
    return {"at": scene["at"], "evidence": g, "hold": reasons, "play": False}


def match_card(row, obs):
    if not row["at"] <= obs["time"] < row["end"] or len(sm.slim(row["text"])) < 3:
        return None
    matches = [
        b
        for b in obs["boxes"]
        if b["confidence"] >= 0.4
        and SequenceMatcher(None, sm.slim(row["text"]), sm.slim(b["text"])).ratio()
        >= 0.82
    ]
    return matches[0]["rect"] if len(matches) == 1 else None


def review(
    out, adapter, python, model, words, motion, notes, mixed, cuts, duration, vision
):
    import studio as s

    if (adapter / "cuts.json").is_file():
        s.dump(
            out / "cut-review.json",
            cut_review(s.read(adapter / "cuts.json"), cuts, words, motion),
        )
    examples = s.read(adapter / "targets.json")
    sound = s.read(adapter / "sound.json")
    scenes = []
    for t in sorted(
        {n["cue"][0] for n in notes}
        | {int(m["t"]) for m in motion if int(m["t"]) % 3 == 0}
    ):
        q = sm.scene(words, motion, t)
        if re.search("시발|씨발|병신", q["line"]):
            continue
        if q["uncertain"] or q["sensitive"] or len(q["line"]) < 6:
            continue
        import local_writer

        q["setup"] = " ".join(
            w[2].strip()
            for w in words
            if t - 11 <= w[0] and w[1] <= t - 2.7 and w[3] >= 0.55
        )
        import story_beats

        q["callback"] = story_beats.recall(words, t, q["line"], sm.fm.RISK)
        if (adapter / "intent-enabled.json").is_file():
            import restraint

            q["intent"] = restraint.intent(q)
        if sm.fm.RISK.search(q["setup"]):
            q["setup"] = ""
        if (
            not local_writer.reaction_options(q)
            and q["signal"] == "neutral"
            and "?" not in q["line"]
        ):
            continue
        q["reveal"] = max(
            [t]
            + [
                w[1]
                for w in words
                if t - 2.7 < w[1] and w[0] < t + 1.2 and w[2].strip() in q["line"]
            ]
        )
        if story_beats.turns(q):
            q["reveal"] = story_beats.payoff(words, q)
        if scenes and t - scenes[-1]["at"] < 6:
            continue
        scenes.append(q)
    source = out / "writer-input.json"
    dest = out / "writer-output.json"
    import local_writer

    scenes.sort(key=lambda q: (not bool(local_writer.reaction_options(q)), q["at"]))
    s.dump(source, scenes[:40])
    subprocess.run(
        [
            python,
            Path(__file__).with_name("local_writer.py"),
            model,
            adapter,
            source,
            dest,
        ],
        check=True,
        timeout=600,
    )
    rows = sorted(s.read(dest), key=lambda r: r["at"])
    for r in rows:
        x = r["candidate"]
        r["reviewOnly"] = True
        r["hold"] = reject(x, r["line"], examples)
        if r.get("losses") and r["hold"] == "ungrounded":
            r["hold"] = ""
        examples.append(x)
        if not r.get("losses") and not r["hold"]:
            r["hold"] = "unverified free text"
        r["sound"] = advise(sound, x, r, mixed)
    import pair_cues

    for r in rows:
        if r["hold"] or not r.get("losses"):
            continue
        t = max(r["at"] + 0.4, r["reveal"])
        if t > r["at"] + 2.5:
            r["hold"] = "late reveal"
            continue
        nearby = [c for c in cuts if r["at"] < c <= t + 0.6]
        if len(nearby) > 1:
            r["hold"] = "rapid cuts"
            continue
        if nearby:
            t = max(t, nearby[0])
        end = min(t + 2.1, next((c for c in cuts if c > t), duration))
        if end - t < max(1.5, len(r["candidate"]) / 9) or any(
            n["cue"][0] < end + 0.5 and n["cue"][1] > t - 0.5 for n in notes
        ):
            r["hold"] = "short shot or collision"
            continue
        if not person_visible(motion, t, end):
            r["hold"] = "reaction left frame"
            continue
        extra, _ = pair_cues.screen_guard(
            [
                {
                    "cue": [t, end, "reply", r["candidate"], ""],
                    "source": r["line"],
                    "signal": "writer-ranked",
                    "reviewOnly": True,
                }
            ],
            vision,
        )
        if not extra:
            r["hold"] = "screen conflict"
        notes.extend(extra)
    import restraint

    notes[:], held, quiet = restraint.evaluate(notes, words)
    s.dump(out / "restraint.json", {"held": held, "quiet": quiet})
    for item in held:
        for r in rows:
            if r["candidate"] == item["note"]["cue"][3] and not r["hold"]:
                r["hold"] = "; ".join(item["reasons"])
    notes.sort(key=lambda n: n["cue"][0])
    s.dump(dest, rows)
    s.dump(
        out / "sound-evidence.json",
        [
            advise(sound, n["cue"][3], sm.scene(words, motion, n["cue"][0]), mixed)
            for n in notes
        ],
    )
    evidence = s.read(out / "sound-evidence.json")
    for row in evidence:
        for region in quiet:
            if region["start"] - 0.4 <= row["at"] <= region["end"] + 0.4:
                row["hold"].extend(region["reasons"])
    s.dump(out / "sound-evidence.json", evidence)
    if (adapter / "wave-profile.json").is_file():
        import effect_match

        s.dump(
            out / "wave-review.json",
            effect_match.audition(
                notes,
                s.read(out / "sound-evidence.json"),
                s.read(adapter / "wave-profile.json"),
            ),
        )
    return {"total": len(rows), "review": sum(not r["hold"] for r in rows)}


def reject(x, line, seen):
    if (
        not 2 <= len(sm.slim(x)) <= 18
        or re.search(r"[^가-힣 ㄱ-ㅎ?!.,…()\[\]]", x)
        or sm.fm.RISK.search(x)
    ):
        return "format or risk"
    if sm.slim(x) in sm.slim(line) or any(
        SequenceMatcher(None, sm.slim(x), sm.slim(y)).ratio() >= 0.8 for y in seen
    ):
        return "copy"
    if not any(w[:2] in line for w in re.findall("[가-힣]{2,}", x)):
        return "ungrounded"
    return ""


def library(episodes, samples):
    """Keep pointers to the original graphic, distinct from a rendered sample."""
    index = []
    for key, (path, data) in episodes.items():
        rows, _ = pm.prepare(data)
        for row in rows:
            index.append(
                {
                    "source": str(path),
                    "digest": data["source_digest"],
                    "sequence": data["sequence"],
                    "project": key,
                    "graphic": row["id"],
                    "track": row["track"],
                    "at": row["at"],
                    "end": row["end"],
                    "fonts": row["fonts"],
                    "animated": row["animated"],
                    "sample": samples.get((key, row["id"])),
                }
            )
    return index


def person_visible(motion, start, end):
    samples = [m for m in motion if start <= m["t"] < end]
    return bool(samples) and sum(bool(m.get("people")) for m in samples) * 2 >= len(
        samples
    )


def cut_context(words, motion, t):
    q = sm.scene(words, motion, t)
    return (q["signal"], q["speech"], "?" in q["line"]), q


def learn_cuts(pairs, events, cuts, words, motion):
    """Fit on aligned frames including silent negatives, never on selected hits only."""
    bins = defaultdict(list)
    assigned = set()
    for t in cuts:
        pair = min(pairs, key=lambda p: abs(t - p["at"]), default=None)
        if not pair or abs(t - pair["at"]) > 1:
            continue
        u = t - pair["at"] + pair["master"]
        hit = min(
            (
                j
                for j, e in enumerate(events)
                if abs(e["at"] - u) <= 0.45 and j not in assigned
            ),
            key=lambda j: abs(events[j]["at"] - u),
            default=None,
        )
        sample = None
        if hit is not None:
            assigned.add(hit)
            e = events[hit]
            sample = (e["at"] - u, e["band"], e["peak"])
        key, _ = cut_context(words, motion, t)
        bins[str(key)].append(sample)
    result = {}
    for k, items in bins.items():
        hits = [h for h in items if h]
        if len(hits) < 3:
            continue
        result[k] = {
            "n": len(items),
            "hits": len(hits),
            "offset": median(h[0] for h in hits),
            "band": Counter(h[1] for h in hits).most_common(1)[0][0],
            "reference_peak": median(h[2] for h in hits),
        }
    return result


def cut_review(profile, cuts, words, motion):
    rows = []
    for t in cuts:
        key, q = cut_context(words, motion, t)
        g = profile.get(str(key))
        if not g or q["sensitive"] or t + g["offset"] < 0:
            continue
        rows.append(
            {
                "at": t + g["offset"],
                "cut": t,
                "play": False,
                "reviewOnly": True,
                "evidence": g,
                "rate": g["hits"] / g["n"],
            }
        )
    result = []
    for row in sorted(rows, key=lambda r: -r["rate"]):
        if all(abs(other["at"] - row["at"]) >= 7 for other in result):
            result.append(row)
    return sorted(result, key=lambda r: r["at"])
