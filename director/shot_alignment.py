"""Find ordered, distinctive visual anchors without assuming a constant offset."""
import numpy as np


def anchors(source, reference, fps=2, stride=10, max_error=17, margin=4):
    """Input arrays of small grayscale frames sampled at the same fps."""
    if fps <= 0 or stride <= 0:
        raise ValueError("positive sampling intervals required")
    if len(source) == 0 or len(reference) == 0:
        return []
    def features(frames):
        a = np.asarray(frames, dtype=np.float32).reshape(len(frames), -1)
        return a - a.mean(axis=1, keepdims=True)
    x, y = features(source), features(reference)
    if x.shape[1] != y.shape[1]:
        raise ValueError("frame shape mismatch")
    candidates = []
    for i in range(0, len(x), max(1, round(fps * stride))):
        if x[i].std() < 18:
            continue
        distances = np.abs(y - x[i]).mean(axis=1)
        j = int(distances.argmin())
        other = distances[np.abs(np.arange(len(y)) - j) > fps * 2]
        if (not other.size or distances[j] > max_error
                or other.min() - distances[j] < margin):
            continue
        candidates.append((i, j, float(distances[j])))
    paths = []
    for item in candidates:
        best = max((p for p in paths if p[-1][1] < item[1]), key=len, default=[])
        paths.append(best + [item])
    return [dict(source=i / fps, reference=j / fps, error=round(e, 2))
            for i, j, e in max(paths, key=len, default=[])]
