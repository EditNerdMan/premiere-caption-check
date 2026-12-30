"""Local corpus and lossless Premiere project retrieval. No uploads."""

import hashlib
import re
import shutil
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

import project_memory as pm
import scene_memory as sm


def sha(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def restore(source, target, expected):
    """Extract a whole original project; never rebuild proprietary text payloads."""
    source, target = Path(source), Path(target)
    if not expected or sha(source) != expected:
        raise ValueError("Source identity changed")
    with target.open("xb") as output, source.open("rb") as inp:
        shutil.copyfileobj(inp, output)
    if sha(target) != expected:
        raise ValueError("Copy mismatch")
    return expected


def locate(index, program, key, graphic):
    matches = [
        r
        for r in index[program]
        if r["project"] == key and str(r["graphic"]) == str(graphic)
    ]
    if len(matches) != 1:
        raise ValueError("Missing or ambiguous graphic")
    return matches[0]


def box_match(row, obs):
    if not row["at"] <= obs["time"] < row["end"]:
        return None
    text = sm.slim(row["text"])
    if len(text) < 3:
        return None
    boxes = [b for b in obs["boxes"] if b["confidence"] >= 0.4]
    matches = []
    for b in boxes:
        score = SequenceMatcher(None, text, sm.slim(b["text"])).ratio()
        if score >= 0.82:
            matches.append((score, b))
    return matches[0] if len(matches) == 1 else None


def linked(episode, rows, observations, words):
    """Keep speech alignment distinct from the caption label. Never use future context as a prompt."""
    seen = set()
    previous = []
    for r, o, role in zip(rows, observations, pm.roles(rows), strict=True):
        match = box_match(r, o)
        if not match:
            continue
        t = o["time"]
        x = " ".join(r["text"].split())
        token = sm.slim(x)
        key = (round(t * 2), token)
        if key in seen:
            continue
        seen.add(key)
        w = [z for z in words if z[0] < t + 0.7 and z[1] > t - 2.7 and z[3] >= 0.45]
        line = " ".join(z[2].strip() for z in w)
        prev = [
            p[1]
            for p in previous[-6:]
            if r["at"] - 8 < p[0] <= r["at"] and sm.slim(p[1]) != token
        ]
        speech = sm.slim(line)
        same = token in speech or SequenceMatcher(None, token, speech).ratio() >= 0.65
        if same or role == "dialogue-like":
            kind = "speech"
        elif (
            line
            and role in ("aside", "situation-candidate")
            and len(x) <= 26
            and not re.search(r"출처|자료|제공|제작|협찬|기자|[0-9]{3}", x)
        ):
            kind = "review"
        else:
            kind = "other"
        yield {
            "episode": episode,
            "id": r["id"],
            "at": t,
            "start": r["at"],
            "end": r["end"],
            "target": x,
            "role": kind,
            "context": prev[-2:],
            "line": line,
            "font": pm.typeface(r),
            "rect": match[1]["rect"],
            "similarity": round(match[0], 4),
        }
        previous.append((r["end"], x))


def split(rows, validation):
    train = []
    valid = []
    seen = set()
    for r in sorted(rows, key=lambda r: r["episode"] not in validation):
        token = sm.slim(r["target"])
        if token in seen or not r["line"] or r["role"] == "other":
            continue
        seen.add(token)
        (valid if r["episode"] in validation else train).append(r)
    return train, valid


def style_memory(rows):
    """Empirical placement model. Separate dialogue and editorial candidates."""
    groups = {}
    for r in rows:
        if not r["font"]:
            continue
        key = (r["role"], pm.feature(r["target"]))
        groups.setdefault(key, []).append(r)
    from statistics import median

    model = {}
    for (role, feature), items in groups.items():
        font, n = Counter(i["font"] for i in items).most_common(1)[0]
        selected = [i for i in items if i["font"] == font]
        if n < 3:
            continue
        y = median(r["rect"][1] + r["rect"][3] / 2 for r in selected)
        example = min(selected, key=lambda r: abs(r["rect"][1] + r["rect"][3] / 2 - y))
        model[role + "/" + feature] = {
            "n": n,
            "font": font,
            "center": y,
            "episode": example["episode"],
            "graphic": example["id"],
        }
    return model


def native_context(rows):
    """Historical timeline context only. No claim of screen or voice confirmation."""
    recent = []
    for r, role in zip(rows, pm.roles(rows), strict=True):
        recent = [prev for prev in recent if prev["end"] >= r["at"] - 8]
        context = " ".join(
            q["text"] for q in recent if q["at"] < r["at"] and q["text"] != r["text"]
        )
        if role == "dialogue-like":
            recent.append(r)
        if not context:
            continue
        target = " ".join(r["text"].split())
        if len(target) > 32 or sm.slim(target) in sm.slim(context):
            continue
        yield {
            "at": r["at"],
            "id": r["id"],
            "line": context[-100:],
            "target": target,
            "role": role,
        }


def intent(line):
    if re.search("아니|근데|그런데|하지만|반대로", line):
        return "turn"
    if re.search(r"\?|나요|까요|왜|어떻게", line):
        return "ask"
    if re.search("진짜|정말|너무|아이고|우와", line):
        return "emphasis"
    return "plain"


def symbols(text):
    # Reduce symbols to formatting and common endings. Do not generate names from the corpus.
    tail = re.sub("[^가-힣]", "", text)[-2:]
    return [
        pm.feature(text),
        str(min(6, len(text) // 4)),
        tail
        if tail
        in {
            "하는",
            "는중",
            "중인",
            "인가",
            "까지",
            "할까",
            "부터",
            "하다",
            "등장",
            "시작",
            "완료",
            "성공",
            "실패",
            "다시",
        }
        else "etc",
    ]


def train_style(records):
    """Estimate P(copy style | dialogue intent) only on editorial candidates."""
    profile = {}
    seen = set()
    for row in records:
        if row["role"] not in {"aside", "situation-candidate", "review"}:
            continue
        token = sm.slim(row["target"])
        if len(token) < 3 or token in seen or token in sm.slim(row["line"]):
            continue
        seen.add(token)
        for key in (intent(row["line"]), "all"):
            g = profile.setdefault(key, [{}, {}, {}])
            for counts, symbol in zip(g, symbols(row["target"]), strict=True):
                counts[symbol] = counts.get(symbol, 0) + 1
    return profile


def rank(profile, line, options):
    import math

    g = profile.get(intent(line), [])
    if not g or sum(g[0].values()) < 10:
        g = profile.get("all", [])

    def score(x):
        return sum(
            math.log(
                (counts.get(sym, 0) + 1) / (sum(counts.values()) + len(counts) + 1)
            )
            for counts, sym in zip(g, symbols(x))
        )

    return sorted(options, key=score, reverse=True)


def draft_rows(profile, words, motion, cuts, duration, vision, existing):
    import local_writer
    import pair_cues

    used = set()
    extra = []
    first_seen = {}
    for index, w in enumerate(words):
        t = w[1]
        if w[3] < 0.55:
            continue
        pause = (
            index + 1 < len(words)
            and words[index + 1][0] - t < 0.22
            and not w[2].endswith(("?", "!"))
        )
        if t > duration - 1.6:
            break
        line = " ".join(
            q[2].strip()
            for q in words[max(0, index - 15) : index + 1]
            if q[0] > t - 4 and q[3] > 0.4
        )
        if sm.fm.RISK.search(line) or re.search("시발|씨발|병신", line):
            continue
        options = local_writer.choices(line)
        if not options:
            continue
        if re.search("안 맞아|못 치면", line):
            continue
        first = first_seen.setdefault(options[0], t)
        if t - first > 1.6 or (
            pause
            and not re.search("갈아엎|어떻게 정해|몇 대 몇|마지막|앞으로|집중", line)
        ):
            continue
        next_cut = next((c for c in cuts if c > t), duration)
        if next_cut - t < 1.2:
            t = next_cut
        end = min(t + 2.2, next((c for c in cuts if c > t), duration))
        if end - t < 1.55 or any(
            n["cue"][0] < end + 1 and n["cue"][1] > t - 1 for n in existing + extra
        ):
            continue
        import editor_memory as em

        if not em.person_visible(motion, t, end) and not re.search(
            "규칙|룰|몇 대 몇|갈아엎|어떻게 정해", line
        ):
            continue
        choice = rank(profile, line, options)[0]
        if (
            choice in used
            or sm.slim(choice) in sm.slim(line)
            or len(choice) > 9 * (end - t)
        ):
            continue
        accepted, _ = pair_cues.screen_guard(
            [
                {
                    "cue": [t, end, "reply", choice, ""],
                    "source": line,
                    "signal": "context-rank",
                    "reviewOnly": True,
                }
            ],
            vision,
        )
        if accepted:
            used.add(choice)
            extra.extend(accepted)
    return extra


def paired_time(manual, automated):
    """Require equivalent reviewed outputs. Never convert runtime into labor saved."""
    if not manual or not automated:
        return None
    for key in ("source_digest", "scope", "qc"):
        if not manual.get(key) or manual[key] != automated.get(key):
            return None
    if manual["qc"] != "approved":
        return None
    import math

    a = manual["active_seconds"]
    b = automated["active_seconds"]
    if not math.isfinite(a) or not math.isfinite(b) or a <= 0 or b < 0:
        raise ValueError("duration")
    return round(100 * (a - b) / a, 2)


def dialogue_sheet(words, duration):
    from collections import deque

    import studio as s

    rows = []
    recent = deque(maxlen=4)
    for start, end, text, confidence in s.lines(words):
        a = round(max(0, start) * 1000)
        b = round(min(end, duration) * 1000)
        if rows and a < rows[-1]["end"]:
            a = rows[-1]["end"]
        if b <= a or not text.strip():
            continue
        reasons = []
        if confidence < 0.45:
            reasons.append("confidence")
        if len(text) * 1000 / (b - a) > 12:
            reasons.append("speed")
        if sm.slim(text) in recent:
            reasons.append("repeat")
        recent.append(sm.slim(text))
        rows.append({"start": a, "end": b, "text": text, "hold": reasons})
    return rows


def srt(rows):
    def timestamp(ms):
        h, rem = divmod(ms, 3600000)
        m, rem = divmod(rem, 60000)
        s, f = divmod(rem, 1000)
        return f"{h:02}:{m:02}:{s:02},{f:03}"

    return "".join(
        f"{i}\n{timestamp(r['start'])} --> {timestamp(r['end'])}\n{r['text']}\n\n"
        for i, r in enumerate(rows, 1)
    )


def apply(bundle, plan, words, motion, cuts, duration, vision, out):
    import sound_choice
    import studio as s

    notes = plan["notes"]
    for n in notes[:]:
        if "줄자" in n["cue"][3] and not re.search(
            "크기|이만큼|요만큼|길이|높이|너비|센티|얼마나 큰", n["source"]
        ):
            notes.remove(n)
            plan.setdefault("bank_holds", []).append(dict(n, reason="no size evidence"))
    extra = draft_rows(bundle["style"], words, motion, cuts, duration, vision, notes)
    import restraint

    notes[:], held, quiet = restraint.evaluate(notes + extra, words)
    extra = [n for n in extra if n in notes]
    s.dump(out / "bank-restraint.json", {"held": held, "quiet": quiet})
    sounds = []
    for n in notes:
        at, _, _, text, _ = n["cue"]
        q = sm.scene(words, motion, at)
        d = sound_choice.decide(
            bundle["choice"],
            bundle["program"],
            text,
            "aside" if pm.feature(text) == "aside" else "situation-candidate",
            at,
            plan["mixed"],
            q["speech"],
        )
        if q["sensitive"] or q["uncertain"]:
            d["hold"].append("context")
            d["listen"] = False
        sounds.append(d)
    restraint.audition(sounds, words, quiet, duration)
    rows = dialogue_sheet(words, duration)
    s.dump(out / "dialogue-review.json", rows)
    (out / "dialogue-review.srt").write_text(srt(rows))
    s.dump(out / "learned-sound.json", sounds)
    plan["bank"] = {
        "added": len(extra),
        "speech": len(rows),
        "flagged": sum(bool(r["hold"]) for r in rows),
    }


def validate_template(model, rows):
    """Enable a template category only when both face and position transfer."""
    from statistics import median

    observations = {}
    for r in rows:
        key = r["role"] + "/" + pm.feature(r["target"])
        sample = model.get(key)
        if not sample or sample["episode"] == r["episode"]:
            continue
        error = abs(sample["center"] - r["rect"][1] - r["rect"][3] / 2) * 1080
        observations.setdefault(key, []).append((sample["font"] == r["font"], error))
    passed = {}
    audit = {}
    for key in model:
        pairs = observations.get(key, [])
        n = len(pairs)
        ok = sum(font and error <= 12 for font, error in pairs)
        accepted = n >= 10 and ok / n >= 0.95
        if accepted:
            passed[key] = model[key]
        audit[key] = {
            "samples": n,
            "within_tolerance": ok,
            "approved_for_preview": accepted,
            "median_error": median(e for _, e in pairs) if n else None,
        }
    return passed, audit


def main():
    import argparse
    import json
    import os

    import sound_choice

    os.umask(0o077)
    parser = argparse.ArgumentParser(
        description="Local project archive and review profiles"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    get = sub.add_parser("restore")
    for field in ("index", "program", "project", "graphic", "output"):
        get.add_argument(field)
    gate = sub.add_parser("validate")
    gate.add_argument("training")
    gate.add_argument("validation")
    gate.add_argument("output")
    fit = sub.add_parser("fit")
    fit.add_argument("manifest")
    fit.add_argument("out")
    fit.add_argument("--program", default="unseen")
    args = parser.parse_args()
    if args.command == "validate":
        train, valid = [
            json.loads(Path(p).read_text()) for p in (args.training, args.validation)
        ]
        if {r["episode"] for r in train} & {r["episode"] for r in valid}:
            parser.error("Overlapping episodes")
        if len({r["program"] for r in train + valid}) != 1:
            parser.error("Use one program")
        approved, audit = validate_template(style_memory(train), valid)
        with Path(args.output).open("x") as out:
            json.dump({"templates": approved, "audit": audit}, out)
        return
    if args.command == "restore":
        meta = locate(
            json.loads(Path(args.index).read_text()),
            args.program,
            args.project,
            args.graphic,
        )
        dest = Path(args.output)
        if dest.suffix.lower() != ".prproj":
            parser.error("Choose a new .prproj")
        restore(meta.get("project_copy") or meta["source"], dest, meta["digest"])
        print(
            json.dumps(
                {k: meta[k] for k in ("sequence", "track", "at", "end", "graphic")},
                ensure_ascii=False,
            )
        )
        return
    root = Path(args.out)
    root.mkdir()
    path = Path(args.manifest)
    manifest = json.loads(path.read_text())
    records = []
    groups = {}
    linked_rows = []
    seen = set()
    excluded = set(manifest.get("exclude", []))
    for entry in manifest["inputs"]:
        if entry["episode"] in excluded:
            continue

        def read(key, entry=entry):
            return json.loads((path.parent / entry[key]).read_text())

        data = read("project")
        identity = data["source_digest"], data["sequence"]
        if not identity[0] or identity in seen:
            raise ValueError("Duplicate or unknown source")
        seen.add(identity)
        rows, fx = pm.prepare(data)
        if fx:
            groups.setdefault(identity[0], []).extend(
                sound_choice.examples(entry["program"], rows, fx)
            )
        records.extend(native_context(rows))
        if "observations" in entry:
            linked_rows.extend(
                dict(row, program=entry["program"])
                for row in linked(
                    entry["episode"],
                    read("rows"),
                    read("observations"),
                    read("words") if "words" in entry else [],
                )
            )
    if not seen:
        raise ValueError("No training inputs")

    def write(name, data):
        (root / name).write_text(json.dumps(data, ensure_ascii=False))

    write(
        "bundle.json",
        {
            "program": args.program,
            "style": train_style(records),
            "choice": sound_choice.fit(groups),
        },
    )
    write("sound-audit.json", sound_choice.audit(groups))
    write("linked.json", linked_rows)
    write(
        "summary.json",
        {"sequences": len(seen), "contexts": len(records), "matched": len(linked_rows)},
    )


if __name__ == "__main__":
    main()
