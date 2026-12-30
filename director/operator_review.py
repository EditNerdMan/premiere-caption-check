"""Operator review. Original media and suggestions remain immutable."""

import hashlib
import os
import re
import sys
from pathlib import Path

import show_pass as sp


def turns(words, cuts, duration, notes):
    result = list(notes)
    used = set()
    for i, (a, b, text, p) in enumerate(words[:-1]):
        if p < 0.65 or not text.strip().endswith("?"):
            continue
        c, _d, answer, conf = words[i + 1]
        if conf < 0.7 or not 0 <= c - b < 1.4:
            continue
        near = "".join(w[2] for w in words[max(0, i - 6) : i + 4])
        if re.search("부상|추모|피해|울음|고통|사망|응급|사고|죄송|죽", near):
            continue
        clean = answer.strip().rstrip(".!,")
        if clean in ("아니", "아니요", "아닙니다", "아니에요"):
            line = "돌아온 대답은 ‘" + clean + "’"
        elif clean in ("네", "예", "맞아요", "그렇죠") and c - b < 0.36:
            line = "망설임 없이 ‘" + clean + "’"
        elif clean in ("글쎄요", "음", "어") and c - b > 0.6:
            line = "잠시 뜸 들인 대답"
        else:
            continue
        end = min(c + 2, next((t for t in cuts if t > c), duration), duration)
        if (
            end - c < max(1.4, len(line) / 10)
            or line in used
            or any(n["cue"][0] < end + 3 and n["cue"][1] > c - 3 for n in result)
        ):
            continue
        used.add(line)
        result.append(
            {
                "cue": [c, end, "reply", line, ""],
                "source": near,
                "signal": "exchange",
                "reviewOnly": True,
            }
        )
    return sorted(result, key=lambda n: n["cue"][0])


def rows_for(plan):
    return [
        {
            "id": i,
            "at": n["cue"][0],
            "original": n["cue"][3],
            "text": n["cue"][3],
            "source": n["source"],
            "state": "pending",
        }
        for i, n in enumerate(plan["notes"])
    ]


def review(plan, rows):
    base = rows_for(plan)
    script = []
    counts = {"pending": 0, "accept": 0, "edit": 0, "reject": 0}
    for old, r, n in zip(base, rows, plan["notes"], strict=True):
        if (
            any(r[k] != old[k] for k in ("id", "at", "original", "source"))
            or r["state"] not in counts
        ):
            raise ValueError("Review mismatch")
        state = r["state"]
        counts[state] += 1
        if state in ("accept", "edit"):
            text = r["text"].strip()
            if (
                not text
                or len(text) > 45
                or "\n" in text
                or (state == "accept") != (text == old["original"])
            ):
                raise ValueError("Check caption decision")
            q = n["cue"].copy()
            q[3] = text
            script.append(q)
    total = len(rows) - counts["pending"]
    return dict(
        plan,
        script=script,
        approved_fx=[],
        operator=dict(
            **counts, reviewed=total, adoption=(len(script) / total if total else None)
        ),
    )


def fingerprint(src):
    digest = hashlib.sha256()
    for name in (
        "picture.mp4",
        "program.wav",
        "words.json",
        "vision.json",
        "cuts.json",
    ):
        with (src / name).open("rb") as f:
            digest.update(str(os.fstat(f.fileno()).st_size).encode() + b":")
            while chunk := f.read(1048576):
                digest.update(chunk)
    return digest.hexdigest()


def main():
    import av

    import beats
    import studio as s

    os.umask(0o077)
    cmd, path, dest, *options = sys.argv[1:]
    out = Path(dest)
    src = Path(path)
    import story_memory

    if cmd == "learn":
        story_memory.learn(src, out, options[0] if options else None)
        return
    if cmd == "approved":
        plan = s.read(src / "plan.json")
        ready = review(plan, s.read(src / "votes.json"))
        if not ready["script"]:
            raise ValueError("채택된 자막이 없습니다")
        media = Path(s.read(src / "local.json")["source"])
        if fingerprint(media) != plan["digest"]:
            raise ValueError("Source changed")
        sp.render(media, out, ready)
        return
    if cmd != "draft":
        raise ValueError("Unknown review command")
    if "--timeline-preview" in options:
        import soundstage

        measured = soundstage.meter(src / "program.wav")
        if measured.get("truePeakDBTP") is None:
            raise ValueError("Hold silent program before using cached transcript")
    out.mkdir()
    picture = src / "picture.mp4"
    if not (src / "cuts.json").exists():
        # Do not write into the input.
        local = out / "Analysis"
        local.mkdir()
        for name in ("picture.mp4", "program.wav", "vision.json", "words.json"):
            (local / name).symlink_to((src / name).resolve())
        s.dump(local / "cuts.json", beats.cuts(picture))
        src = local
    motion = src / "motion.json"
    if not motion.exists():
        motion = out / "motion.json"
        s.run(s.HERE / "gestures", picture, motion)
    plan = sp.decide(
        src,
        Path(options[options.index("--series") + 1])
        if "--series" in options
        else out / "series-design.json",
        s.read(motion),
        mixed="--dry-dialogue" not in options,
    )
    with av.open(str(picture)) as f:
        st = f.streams.video[0]
        duration = st.frames / float(st.average_rate)
    plan["notes"] = turns(
        s.read(src / "words.json"), s.read(src / "cuts.json"), duration, plan["notes"]
    )
    import align
    import pair_cues

    words = s.read(src / "words.json")
    plan["notes"] = pair_cues.write_beats(
        words,
        s.read(src / "cuts.json"),
        duration,
        plan["notes"],
        plan["design"].get("paired"),
    )
    plan["listen_only"] = (
        pair_cues.recover(
            words,
            align.energy(src / "program.wav"),
            plan["decisions"],
            pair_cues.WEIGHTS,
            plan.get("silence", []),
            mixed=plan["mixed"],
        )
        if not plan["mixed"]
        else []
    )
    # Run the optional model only in its own installed environment.
    python = s.HERE / "defaults/llm/bin/python"
    model = s.HERE / "defaults/model"
    if python.is_file() and model.is_dir() and "--no-writer" not in options:
        import subprocess

        draft = out / "topics.json"
        s.dump(out / "active-style.json", plan["design"])
        try:
            subprocess.run(
                [
                    python,
                    s.HERE / "scene_writer.py",
                    src,
                    out / "active-style.json",
                    model,
                    draft,
                ],
                check=True,
                timeout=900,
            )
        except (subprocess.SubprocessError, OSError):
            plan["writer"] = "unavailable"
        else:
            plan["notes"] = pair_cues.merge_topics(
                plan["notes"],
                s.read(draft),
                s.read(src / "cuts.json"),
                duration,
                plan["design"].get("paired", {}).get("spacing", 8),
            )
            plan["writer"] = "review"
    import finishing_memory

    habits = plan["design"].get("habits", {})
    plan["notes"].extend(
        finishing_memory.beats(words, s.read(src / "cuts.json"), duration, habits)
    )
    plan["notes"] = (
        finishing_memory.contrasts(words, s.read(src / "cuts.json"), duration, habits)
        + plan["notes"]
    )
    scenes = plan["design"].get("scenes")
    if scenes:
        import scene_memory

        added, scene_reviews = scene_memory.proposals(
            words,
            s.read(motion),
            s.read(src / "cuts.json"),
            duration,
            scenes,
            plan["mixed"],
        )
        plan["notes"] = added + plan["notes"]
        plan["scene_review"] = scene_reviews
    plan["digest"] = fingerprint(src)
    plan["notes"], plan["held_personal"] = story_memory.personalize(
        plan["notes"],
        words,
        s.read(src / "cuts.json"),
        duration,
        plan["design"],
        plan["digest"],
    )
    plan["notes"], plan["held_overlay"] = pair_cues.screen_guard(
        plan["notes"], s.read(src / "vision.json")
    )
    if habits:
        plan["notes"], plan["held_copy"] = finishing_memory.guard_copy(plan["notes"])
    if scenes:
        plan["notes"], plan["held_scene_copy"] = scene_memory.trim(plan["notes"])
        active = {
            n["cue"][0] for n in plan["notes"] if n["signal"].startswith("scene-")
        }
        plan["listen_only"].extend(
            {
                "at": q["at"],
                "why": "장면별 청취 후보 · " + str(q["band"]),
                "play": False,
            }
            for q in plan["scene_review"]
            if not q["hold"] and q["at"] in active
        )
    import project_memory

    if "--personal-writer" in options:
        import editor_memory

        plan["personal_writer"] = editor_memory.review(
            out,
            Path(options[options.index("--personal-writer") + 1]),
            python,
            model,
            words,
            s.read(motion),
            plan["notes"],
            plan["mixed"],
            s.read(src / "cuts.json"),
            duration,
            s.read(src / "vision.json"),
        )
    if "--scene-bank" in options:
        import scene_bank

        scene_bank.apply(
            s.read(Path(options[options.index("--scene-bank") + 1])),
            plan,
            words,
            s.read(motion),
            s.read(src / "cuts.json"),
            duration,
            s.read(src / "vision.json"),
            out,
        )
    references = project_memory.advise(plan, duration)
    if habits:
        finishing_memory.filter_sound(
            references, words, s.read(src / "cuts.json"), habits
        )
    if references:
        s.dump(out / "archive-review.json", references)
    plan["script"] = [n["cue"] for n in plan["notes"]]
    s.dump(out / "local.json", {"source": str(src.resolve())})
    s.dump(out / "plan.json", plan)
    s.dump(out / "votes.json", rows_for(plan))
    s.dump(
        out / "sound.json",
        sorted(
            [
                {"at": r["at"], "why": ", ".join(r["hold"]) or "추천 · 미삽입"}
                for r in plan["decisions"]
            ]
            + plan["listen_only"],
            key=lambda r: r["at"],
        ),
    )
    if "--timeline-preview" in options:
        import timeline_preview

        timeline_preview.export(src, out / "Draft", plan)
    elif plan["script"]:
        sp.render(src, out / "Draft", plan)
    else:
        # Keep timed sound review available even with no caption suggestions.
        draft = out / "Draft"
        draft.mkdir()
        s.ff(
            "-n",
            "-i",
            picture,
            "-i",
            src / "program.wav",
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-shortest",
            draft / "Watch.mp4",
        )


if __name__ == "__main__":
    main()
