"""Read local Premiere project timing and text. Never write a Premiere project."""

import base64
import gzip
import re
import unicodedata
import xml.etree.ElementTree as ET
from functools import lru_cache

TICKS = 254016000000


def extract(path, selection, *, decisions=False):
    with gzip.open(path) as f:
        raw = f.read(600_000_001)
    if len(raw) > 600_000_000:
        raise ValueError("Project too large")
    ids = {}
    seq = []
    for m in re.finditer(
        rb'\n\t<([\w.]+) ObjectU?ID="([^"]+)"[^>]*>.*?\n\t</\1>', raw, re.DOTALL
    ):
        tag, key = m.groups()
        ids[key] = m.span()
        if tag == b"Sequence":
            seq.append(key)
    blobs = {
        k.decode(): v
        for k, v in re.findall(
            rb'<StartKeyframeValue[^>]*BinaryHash="([^"]+)"[^>]*>([a-zA-Z0-9+/=\s]+)</StartKeyframeValue>',
            raw,
        )
        if v.strip()
    }

    @lru_cache(6000)
    def get(k):
        a, b = ids[k]
        return ET.fromstring(raw[a:b])

    def ref(e):
        if e is None:
            return None
        key = e.get("ObjectRef") or e.get("ObjectURef")
        return get(key.encode()) if key and key.encode() in ids else None

    def text(x):
        chain = ref(x.find(".//Components"))
        if chain is None:
            return
        for part in chain.findall("./ComponentChain/Components/Component"):
            co = ref(part)
            if co is None or co.findtext("MatchName") != "AE.ADBE Text":
                continue
            param = ref(co.find(".//Params/Param"))
            if param is None:
                continue
            e = param.find("StartKeyframeValue")
            if e is None:
                continue
            buf = base64.b64decode(
                (e.text or "").strip() or blobs.get(e.get("BinaryHash"), b"")
            )
            for i in range(len(buf) - 4, max(0, len(buf) - 2048), -4):
                n = int.from_bytes(buf[i : i + 4], "little")
                if n and 0 < len(buf) - i - 4 - n <= 4:
                    try:
                        t = buf[i + 4 : i + 4 + n].decode().strip()
                    except UnicodeDecodeError:
                        continue
                    if t and "\x00" not in t:
                        names = re.findall(rb"[A-Za-z][A-Za-z0-9_-]{5,60}", buf[:i])
                        yield (
                            unicodedata.normalize("NFC", t),
                            [n.decode() for n in names],
                        )
                        break

    results = {}
    for k in seq:
        s = get(k)
        name = unicodedata.normalize("NFC", s.findtext("Name", ""))
        if name not in selection:
            continue
        if name in results:
            raise ValueError("Ambiguous sequence")
        data = {"graphics": [], "effects": [], "duration": 0}
        if decisions:
            from project_memory import observe

            data.update(titles=[], sounds=[], stems=[], unreadable=0)
        for group in map(ref, s.findall("TrackGroups/TrackGroup/Second")):
            if group is None or group.tag not in ("VideoTrackGroup", "AudioTrackGroup"):
                continue
            for j, y in enumerate(group.findall("TrackGroup/Tracks/Track"), 1):
                track = ref(y)
                if track is None or track.findtext("ClipTrack/IsMuted") == "true":
                    continue
                for link in track.findall("ClipTrack/ClipItems/TrackItems/TrackItem"):
                    x = ref(link)
                    if x is None or x.findtext("ClipTrackItem/IsMuted") == "true":
                        continue
                    start, end = [
                        int(x.findtext(".//" + tag, 0)) / TICKS
                        for tag in ["Start", "End"]
                    ]
                    if end <= start:
                        continue
                    if decisions:
                        observe(
                            data,
                            x,
                            ref,
                            group.tag == "VideoTrackGroup",
                            j,
                            start,
                            end,
                            list(text(x)) if group.tag == "VideoTrackGroup" else [],
                        )
                        data["duration"] = max(data["duration"], end)
                        continue
                    if group.tag == "VideoTrackGroup":
                        data["duration"] = max(data["duration"], end)
                        parts = list(text(x))
                        value = " ".join(t for t, _ in parts)
                        if value:
                            data["graphics"].append(
                                [
                                    start,
                                    end,
                                    j,
                                    value,
                                    [n for _, names in parts for n in names],
                                ]
                            )
                    else:
                        sub = ref(x.find("ClipTrackItem/SubClip"))
                        if sub is not None and re.search(
                            "swoosh|whoosh|pop|_fx|effect|efx|효과음|impact",
                            unicodedata.normalize("NFC", sub.findtext("Name", "")),
                            re.IGNORECASE,
                        ):
                            data["effects"].append([start, end, j])
        if not decisions and not data["graphics"]:
            raise ValueError("No readable native text")
        results[name] = data
    get.cache_clear()
    if set(results) != set(selection):
        raise ValueError("Check sequence names")
    return results
