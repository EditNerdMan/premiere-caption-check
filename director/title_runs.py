"""Encode static title runs without redrawing identical frames."""

from fractions import Fraction

import av
import numpy as np
from PIL import Image


def titles(out, rows, rate, width, height, total):
    def runs():
        pos = 0
        for i, row in enumerate(rows, 1):
            if pos < row["start"]:
                yield None, row["start"] - pos
            yield out / f"cards/{i:04}.png", row["end"] - row["start"]
            pos = row["end"]
        if pos < total:
            yield None, total - pos

    tick = Fraction(1, 1) / rate
    pos = 0
    with av.open(str(out / "titles.mov"), "w") as mov:
        st = mov.add_stream("qtrle", rate=rate)
        st.codec_context.width = width
        st.codec_context.height = height
        st.codec_context.pix_fmt = "argb"
        st.codec_context.gop_size = 2
        for index, (path, n) in enumerate(runs()):
            image = Image.open(path) if path else Image.new("RGBA", (width, height))
            frame = av.VideoFrame.from_ndarray(
                np.array(image.convert("RGBA")), format="rgba"
            ).reformat(format="argb")
            image.close()
            packets = []
            for j in range(2):
                frame.pts = index * 2 + j
                frame.time_base = tick
                packets.extend(st.encode(frame))
            if len(packets) != 2 or not packets[0].is_keyframe:
                raise ValueError("Unsupported QTRLE encoder")
            for i in range(n):
                source = packets[min(i, 1)]
                packet = av.Packet(bytes(source))
                packet.stream = st
                packet.is_keyframe = source.is_keyframe
                packet.pts = pos
                packet.dts = pos
                packet.duration = 1
                packet.time_base = tick
                mov.mux(packet)
                pos += 1
        if pos != total or st.encode(None):
            raise ValueError("Unexpected frame count")
