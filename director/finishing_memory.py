"""Private reference fitting and review-only editorial cues."""

import re
import statistics
from collections import Counter

import numpy as np

import project_memory as pm


def measure(clean, master):
    """Estimate a lower-third text treatment from aligned RGB samples."""
    if clean.shape != master.shape or clean.ndim != 4 or clean.shape[-1] != 3:
        raise ValueError("Use matching RGB frame pairs")
    heights = []
    centers = []
    fills = []
    edges = []
    for original, render in zip(clean, master, strict=True):
        h, w = original.shape[:2]
        diff = np.max(np.abs(original.astype(float) - render), axis=2)
        if np.mean(diff[: h // 2] > 45) > 0.055:
            continue
        changed = diff > 55
        bright = changed & (render.min(axis=2) > 175)
        bright[: int(h * 0.65)] = False
        bright[int(h * 0.95) :] = False
        lines = np.where(bright.sum(axis=1) > w * 0.018)[0]
        if not len(lines) or not 0.022 * h <= np.ptp(lines) + 1 <= 0.095 * h:
            continue
        left, right = lines[0], lines[-1] + 1
        band = bright[left:right]
        if band.sum() < w * 0.35:
            continue
        # Only use darker pixels next to changed bright letters.
        halo = np.zeros_like(bright)
        for axis in (0, 1):
            for step in (-1, 1):
                halo |= np.roll(bright, step, axis=axis)
        dark = render[halo & changed & (render.max(axis=2) < 115)]
        if len(dark) < w * 0.08:
            continue
        heights.append((right - left) / h)
        centers.append((left + right) / (2 * h))
        fills.append(np.median(render[left:right][band], axis=0))
        edges.append(np.median(dark, axis=0))
    if len(heights) < 6:
        raise ValueError("Insufficient stable lower thirds")

    def color(values):
        return "#" + "".join(f"{round(x):02X}" for x in np.median(values, axis=0))

    return {
        "samples": len(heights),
        "center": statistics.median(centers),
        "height": statistics.median(heights),
        "fill": color(fills),
        "edge": color(edges),
    }


def profile(episodes):
    """Collect editing habits without transferring example sentences into outputs."""
    lengths = []
    metrics = Counter()
    fonts = Counter()
    for episode in episodes:
        rows, sounds = pm.prepare(episode)
        links = pm.pair(rows, sounds)
        for i, (r, role) in enumerate(zip(rows, pm.roles(rows), strict=True)):
            if role not in ("aside", "situation-candidate"):
                continue
            text = r["text"].strip()
            lengths.append(len(text))
            metrics["brackets"] += int(pm.feature(text) == "aside")
            metrics["questions"] += int(pm.feature(text) == "question")
            metrics["linked"] += int(i in links)
            if pm.typeface(r):
                fonts[pm.typeface(r)] += 1
    if not lengths:
        return {}
    return {
        "count": len(lengths),
        "target": statistics.median(lengths),
        "font": next(iter(dict(fonts.most_common(1))), None),
        **metrics,
    }


RISK = re.compile(
    "추모|사망|사고|피해|응급|부상|유족|폭력|희생|울음|고통|재난|사과|죄송|장례|실종"
)


def beats(words, cuts, duration, style):
    """Pair a spoken setup with a later explicit change or repeated term."""
    if style.get("count", 0) < 20:
        return []
    result = []
    used = set()
    for i, (a, b, word, conf) in enumerate(words):
        if conf < 0.75 or (result and a - result[-1]["cue"][1] < 8):
            continue
        token = word.strip()
        if not re.fullmatch("그런데|근데|하지만|오히려|결국|다시|사실은|반대로", token):
            continue
        prior = [w for w in words[max(0, i - 32) : i] if w[1] > a - 12 and w[3] >= 0.72]
        following = [w for w in words[i + 1 : i + 14] if w[0] < a + 4 and w[3] >= 0.72]
        if len(prior) < 3 or len(following) < 2:
            continue
        context = " ".join(w[2].strip() for w in words[max(i - 32, 0) : i + 14])
        if RISK.search(context):
            continue
        repeated = next(
            (
                w
                for w in following
                if re.fullmatch("[가-힣]{2,7}", w[2].strip())
                and any(p[2].strip() == w[2].strip() for p in prior)
                and not re.search(
                    "그냥|그러|하는|저는|이게|그게|이런|그래서|우리|제가|있는|같은|정말|많이",
                    w[2],
                )
            ),
            None,
        )
        if repeated:
            t = repeated[1]
            subject = repeated[2].strip()
            line = (
                f"또 나온 말, {subject}" if style["target"] >= 10 else f"또 {subject}"
            )
        elif token in ("반대로", "오히려"):
            t = b
            line = "예상과 반대?" if token == "오히려" else "반대로 보면?"
        elif token == "결국" and any("?" in w[2] for w in prior):
            t = b
            line = "그래서 결론은?"
        else:
            continue
        if line in used or ("?" in line and style["questions"] == 0):
            continue
        if style["brackets"] > style["count"] * 0.5:
            line = f"({line})"
        end = min(t + 2.2, duration, next((c for c in cuts if c > t), duration))
        if end - t < max(1.4, len(line) / 9):
            continue
        result.append(
            {
                "cue": [t, end, "turn", line, ""],
                "source": context,
                "signal": "archive-beat",
                "reviewOnly": True,
            }
        )
        used.add(line.strip("()"))
    return result


def filter_sound(advice, words, cuts, style):
    """Veto dialogue collisions and weak asset preferences. Keep evidence."""
    for item in advice:
        q = item.get("sound")
        if not q:
            continue
        t = q["at"]
        near = [w for w in words if w[1] > t - 2 and w[0] < t + 2]
        reason = None
        if not near or RISK.search(" ".join(w[2] for w in near)):
            reason = "context"
        elif any(w[0] < t + 0.24 and w[1] > t - 0.06 for w in near):
            reason = "speech"
        elif not any(abs(c - t) <= 0.32 for c in cuts) and not re.search(
            r"[?!？！]", item["text"]
        ):
            reason = "weak-beat"
        elif q["support"] < 4 or style.get("linked", 0) < 3:
            reason = "support"
        if reason:
            item["sound"] = None
            item["hold"] = reason
    return advice


def paint_reference(text, ref, style, width, height, factor):
    from PIL import Image, ImageDraw

    import localfonts

    if (
        not 0.65 <= ref["center"] <= 0.95
        or not 0.022 <= ref["height"] <= 0.095
        or ref["samples"] < 6
    ):
        raise ValueError("Unsupported reference")
    for field in ("fill", "edge"):
        if not re.fullmatch("#[0-9a-fA-F]{6}", ref[field]):
            raise ValueError("Invalid color")
    if ref.get("strap"):
        import scene_memory

        return scene_memory.strap(text, ref, width, height, factor)
    size = round(min(86, max(46, ref["height"] * height * 1.12)) * factor)
    while size > 18:
        font = localfonts.font_for(style.get("font"), size, True)
        if font.getlength(text) < width * 0.68:
            break
        size -= 2
    stroke = max(2, round(size * 0.055))
    box = font.getbbox(text, stroke_width=stroke)
    tile = Image.new("RGBA", (box[2] - box[0] + 12, box[3] - box[1] + 12))
    ImageDraw.Draw(tile).text(
        (6 - box[0], 6 - box[1]),
        text,
        font=font,
        fill=ref["fill"],
        stroke_width=stroke,
        stroke_fill=ref["edge"],
    )
    return tile


def contrasts(words, cuts, duration, style):
    """Condense parallel topic-marked clauses with an explicit shared action."""
    if style.get("count", 0) < 20:
        return []
    out = []
    for i, (a, _, word, confidence) in enumerate(words):
        head = word.strip()
        if (
            confidence < 0.85
            or not re.fullmatch("[가-힣]{2,5}[은는]", head)
            or head.endswith(
                ("하는", "있는", "같은", "되는", "않은", "라는", "없는", "받는")
            )
        ):
            continue
        for j in range(i + 2, min(i + 7, len(words))):
            other = words[j][2].strip()
            if (
                not re.fullmatch("[가-힣]{2,5}[은는]", other)
                or other[:-1] == head[:-1]
                or words[j][3] < 0.85
            ):
                continue
            left = words[i + 1 : j]
            if not left[-1][2].strip().endswith(("에", "을", "를")):
                continue
            for k in range(j + 2, min(j + 9, len(words))):
                action = re.fullmatch(
                    r"(투자|담당|지원|활용|선택|준비|공급|제공|개발|연구)(?:하|한|했|합).*",
                    words[k][2].strip(),
                )
                if not action or words[k][3] < 0.85 or words[k][0] - a > 12:
                    continue
                segment = words[i : k + 1]
                raw = " ".join(w[2].strip() for w in segment)
                if (
                    RISK.search(raw)
                    or re.search(r"[.!?]|않|못|아니|중단|취소|반대", raw)
                    or min(w[3] for w in segment) < 0.8
                ):
                    break
                label = (
                    f"{head[:-1]}와 {other[:-1]}의 {action[1]}, 어떻게 다를까?"
                    if (ord(head[-2]) - 0xAC00) % 28 == 0
                    else f"{head[:-1]}과 {other[:-1]}의 {action[1]}, 어떻게 다를까?"
                )
                if len(label) > style.get("target", 11) + 6:
                    label = f"{head[:-1]}·{other[:-1]}, {action[1]} 방향은?"
                start = words[k][1]
                end = min(
                    duration, start + 3, next((c for c in cuts if c > start), duration)
                )
                if end - start >= max(1.6, len(label) / 10):
                    out.append(
                        {
                            "cue": [start, end, "question", label, ""],
                            "signal": "parallel",
                            "source": raw,
                            "reviewOnly": True,
                        }
                    )
                break
            break
    return out


def match_scene(rough, master, seconds):
    """Locate a five-frame window in 2 Hz 80x46 luma proxies, allowing reordered shots."""
    if any(
        x.ndim != 3 or x.shape[1:] != (46, 80) or x.dtype != np.uint8
        for x in (rough, master)
    ):
        raise ValueError("Expected 2 Hz uint8 luma proxies")
    t = round(seconds * 2)
    if t < 2 or t + 2 >= len(rough) or len(master) < 18:
        return None
    x = rough[t - 2 : t + 3, 8:33, 5:75:2].astype(float)
    y = master[:, 8:33, 5:75:2].astype(float)
    scores = np.mean(
        [
            np.abs(y[i : i + len(y) - 4] - frame).mean(axis=(1, 2))
            for i, frame in enumerate(x)
        ],
        axis=0,
    )
    best = int(np.argmin(scores))
    other = scores[np.abs(np.arange(len(scores)) - best) > 6]
    if scores[best] >= 16 or not len(other) or other.min() - scores[best] <= 7:
        return None
    return {
        "at": (best + 2) / 2,
        "error": float(scores[best]),
        "margin": float(other.min() - scores[best]),
    }


def guard_copy(notes):
    """Withhold unsupported premises and repeated quiz questions."""
    keep = []
    held = []
    for note in sorted(notes, key=lambda n: n["cue"][0]):
        at, _, _, text, _ = note["cue"]
        source = note["source"]
        reason = None
        if text.endswith("?") and text in source:
            for prefix in ("어느 ", "무슨 ", "어떤 ", "몇 "):
                if (
                    prefix + text in source
                    and len(prefix + text) <= 32
                    and len(prefix + text) <= 11 * (note["cue"][1] - at)
                ):
                    note = dict(
                        note, cue=[*note["cue"][:3], prefix + text, note["cue"][4]]
                    )
                    text = prefix + text
                    break
        if text.startswith("쉽지 않은") and not re.search(
            r"어렵|어려|힘들|곤란|쉽지 않|난관", source
        ):
            reason = "unsupported-difficulty"
        elif text.startswith("숫자로") and not re.search(
            r"비교|차이|비율|퍼센트|증가|감소|통계|배나", source
        ):
            reason = "unsupported-comparison"
        elif text.endswith("?") and any(
            at - r["cue"][0] < 18 and text[-7:] == r["cue"][3][-7:] for r in keep
        ):
            reason = "repeated-question"
        elif text.startswith("왜 ") and not re.search("왜|이유|원인|때문|까닭", source):
            reason = "unsupported-cause"
        if reason:
            held.append(dict(note, reason=reason))
        else:
            keep.append(note)
    return keep, held
