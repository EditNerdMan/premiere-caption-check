from functools import lru_cache
from pathlib import Path

from PIL import ImageFont


@lru_cache(maxsize=1)
def installed():
    from fontTools.ttLib import TTFont, TTLibError

    table = {}
    for folder in (Path.home() / "Library/Fonts", Path("/Library/Fonts")):
        for path in sorted(folder.glob("*")):
            if path.suffix.lower() not in (".ttf", ".otf") or path.name.startswith("."):
                continue
            try:
                with TTFont(path, lazy=True) as f:
                    name = f["name"].getDebugName(6)
                    if name:
                        table.setdefault(name, path)
            except (OSError, TTLibError, ValueError, KeyError):
                continue
    return table


@lru_cache(maxsize=64)
def font_for(name, size, bold):
    if name:
        path = installed().get(name)
        if path:
            try:
                font = ImageFont.truetype(str(path), size)
                if bytes(font.getmask("가")) != bytes(font.getmask("힣")):
                    return font
            except (OSError, ValueError, AttributeError):
                pass
    return ImageFont.truetype(
        "/System/Library/Fonts/AppleSDGothicNeo.ttc", size, index=6 if bold else 4
    )
