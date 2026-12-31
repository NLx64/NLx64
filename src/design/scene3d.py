"""Cameras, hidden-line removal and compact paths.

Each NLx64 repository keeps its own copy with only the parts it draws with, so a
fix here has to be carried to the others by hand.
"""

from __future__ import annotations

import math
from array import array
from collections.abc import Callable, Iterable, Sequence

Vec = tuple[float, float, float]
Pt = tuple[float, float]
Projected = tuple[float, float, float]
Rect = tuple[float, float, float, float]

UNIT = 10


def hash01(*keys: int) -> float:
    h = 2166136261
    for key in keys:
        h ^= key & 0xFFFFFFFF
        h = (h * 16777619) & 0xFFFFFFFF
        h ^= h >> 13
        h = (h * 1274126177) & 0xFFFFFFFF
        h ^= h >> 16
    return h / 4294967296.0


def smoothstep(a: float, b: float, x: float) -> float:
    if a == b:
        return 0.0 if x < a else 1.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def value_noise(x: float, y: float, seed: int = 0) -> float:
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = hash01(ix, iy, seed)
    b = hash01(ix + 1, iy, seed)
    c = hash01(ix, iy + 1, seed)
    d = hash01(ix + 1, iy + 1, seed)
    return (a + (b - a) * ux) * (1 - uy) + (c + (d - c) * ux) * uy


def fbm(x: float, y: float, octaves: int = 4, seed: int = 0) -> float:
    total, amp, norm = 0.0, 1.0, 0.0
    for octave in range(octaves):
        total += amp * value_noise(x, y, seed + octave * 17)
        norm += amp
        amp *= 0.5
        x, y = x * 2.03 + 11.7, y * 2.03 - 5.3
    return total / norm


class SectionCamera:
    """One-point perspective with a shifted lens: the plane z=0 is drawn true to
    scale and verticals stay vertical, as in an architect's section drawing."""

    def __init__(self, cx: float, ground_y: float, scale: float, eye_h: float, dist: float) -> None:
        self.cx, self.scale, self.eye_h, self.dist = cx, scale, eye_h, dist
        self.horizon = ground_y - eye_h * scale

    def __call__(self, p: Vec) -> Projected:
        w = self.dist / max(1e-3, p[2] + self.dist)
        k = self.scale * w
        return (self.cx + p[0] * k, self.horizon + (self.eye_h - p[1]) * k, w)


class ObliqueCamera:
    """Cabinet projection: faces parallel to the sheet keep their true shape and
    depth recedes along one direction."""

    def __init__(self, ox: float, oy: float, scale: float, dx: float, dy: float) -> None:
        self.ox, self.oy, self.scale, self.dx, self.dy = ox, oy, scale, dx, dy

    def __call__(self, p: Vec) -> Projected:
        return (
            self.ox + (p[0] + p[2] * self.dx) * self.scale,
            self.oy - (p[1] - p[2] * self.dy) * self.scale,
            1.0 + p[2] * 1e-3,
        )


class Scene:
    """Fills faces into a depth buffer, then keeps only the visible part of every
    line. The result is a set of layers holding plain 2D polylines."""

    def __init__(
        self,
        camera: Callable[[Vec], Projected],
        view: Rect,
        *,
        res: float = 2.0,
        eps: float = 0.004,
    ) -> None:
        self.camera, self.view, self.res, self.eps = camera, view, res, eps
        self.w = int((view[2] - view[0]) * res) + 1
        self.h = int((view[3] - view[1]) * res) + 1
        self.depth = [array("d", bytes(8 * self.w)) for _ in range(self.h)]
        self.pending: list[tuple[str, list[Projected], float]] = []
        self.knockouts: list[Rect] = []
        self.layers: dict[str, list[list[Pt]]] = {}

    def face(self, pts: Sequence[Vec]) -> None:
        self.face2d([self.camera(p) for p in pts])

    def face2d(self, pts: Sequence[Projected]) -> None:
        for i in range(1, len(pts) - 1):
            self._triangle(pts[0], pts[i], pts[i + 1])

    def _triangle(self, a: Projected, b: Projected, c: Projected) -> None:
        res, vx, vy = self.res, self.view[0], self.view[1]
        ax, ay = (a[0] - vx) * res, (a[1] - vy) * res
        bx, by = (b[0] - vx) * res, (b[1] - vy) * res
        cx, cy = (c[0] - vx) * res, (c[1] - vy) * res
        det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(det) < 1e-9:
            return
        gx = ((b[2] - a[2]) * (cy - ay) - (c[2] - a[2]) * (by - ay)) / det
        gy = ((c[2] - a[2]) * (bx - ax) - (b[2] - a[2]) * (cx - ax)) / det
        y0 = max(0, math.ceil(min(ay, by, cy) - 0.5))
        y1 = min(self.h - 1, math.floor(max(ay, by, cy) - 0.5))
        edges = ((ax, ay, bx, by), (bx, by, cx, cy), (cx, cy, ax, ay))
        for row in range(y0, y1 + 1):
            yc = row + 0.5
            lo, hi = 1e18, -1e18
            for x1, yy1, x2, yy2 in edges:
                if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                    x = x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1)
                    lo, hi = min(lo, x), max(hi, x)
            if lo > hi:
                continue
            i0 = max(0, math.ceil(lo - 0.5))
            i1 = min(self.w - 1, math.floor(hi - 0.5))
            if i0 > i1:
                continue
            line = self.depth[row]
            z = a[2] + (i0 + 0.5 - ax) * gx + (yc - ay) * gy
            for i in range(i0, i1 + 1):
                if z > line[i]:
                    line[i] = z
                z += gx

    def line(self, layer: str, pts: Iterable[Vec], bias: float = 0.0) -> None:
        self.pending.append((layer, [self.camera(p) for p in pts], bias))

    def poly(self, layer: str, pts: Sequence[Vec], bias: float = 0.0) -> None:
        self.face(pts)
        self.line(layer, [*pts, pts[0]], bias)

    def box(
        self,
        layer: str,
        base: Sequence[Pt],
        y0: float,
        y1: float,
        *,
        side: str | None = None,
    ) -> None:
        n = len(base)
        top = [(x, y1, z) for x, z in base]
        bottom = [(x, y0, z) for x, z in base]
        self.face(top)
        self.line(layer, [*top, top[0]])
        for i in range(n):
            j = (i + 1) % n
            self.face((bottom[i], bottom[j], top[j], top[i]))
            self.line(side or layer, (bottom[i], top[i]))
            self.line(side or layer, (bottom[i], bottom[j]))

    def visible(self, x: float, y: float, w: float, bias: float = 0.0) -> bool:
        i = int((x - self.view[0]) * self.res)
        j = int((y - self.view[1]) * self.res)
        if not (0 <= i < self.w and 0 <= j < self.h):
            return False
        limit = w * (1.0 + self.eps + bias)
        if self.depth[j][i] <= limit:
            return True
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = i + di, j + dj
            if 0 <= a < self.w and 0 <= b < self.h and self.depth[b][a] <= limit:
                return True
        return False

    def _blocked(self, x: float, y: float) -> bool:
        x0, y0, x1, y1 = self.view
        if x < x0 or x > x1 or y < y0 or y > y1:
            return True
        return any(a <= x <= c and b <= y <= d for a, b, c, d in self.knockouts)

    def resolve(self, step: float = 0.8) -> dict[str, list[list[Pt]]]:
        for layer, pts, bias in self.pending:
            out = self.layers.setdefault(layer, [])
            run: list[Pt] = []
            for a, b in zip(pts, pts[1:]):
                ax, ay, aw = a
                bx, by, bw = b
                if max(ax, bx) < self.view[0] or min(ax, bx) > self.view[2]:
                    continue
                if max(ay, by) < self.view[1] or min(ay, by) > self.view[3]:
                    continue
                n = max(1, math.ceil(math.hypot(bx - ax, by - ay) / step))
                start = None
                for k in range(n + 1):
                    t = k / n
                    x, y, w = ax + (bx - ax) * t, ay + (by - ay) * t, aw + (bw - aw) * t
                    ok = not self._blocked(x, y) and self.visible(x, y, w, bias)
                    if ok and start is None:
                        start = (x, y)
                        if run and math.hypot(run[-1][0] - x, run[-1][1] - y) > 0.3:
                            if len(run) > 1:
                                out.append(run)
                            run = []
                        if not run:
                            run = [start]
                    if start is not None and (not ok or k == n):
                        if ok:
                            end = (x, y)
                        else:
                            tp = (k - 1) / n
                            end = (ax + (bx - ax) * tp, ay + (by - ay) * tp)
                        if math.hypot(end[0] - run[-1][0], end[1] - run[-1][1]) > 0.05:
                            run.append(end)
                        start = None
                        if not ok:
                            if len(run) > 1:
                                out.append(run)
                            run = []
            if len(run) > 1:
                out.append(run)
        self.pending = []
        return self.layers


def simplify(pts: Sequence[Pt], tol: float) -> list[Pt]:
    if len(pts) < 3:
        return list(pts)
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = pts[a]
        dx, dy = pts[b][0] - ax, pts[b][1] - ay
        norm = math.hypot(dx, dy)
        best, idx = tol, -1
        for i in range(a + 1, b):
            px, py = pts[i][0] - ax, pts[i][1] - ay
            d = abs(px * dy - py * dx) / norm if norm > 1e-9 else math.hypot(px, py)
            if d > best:
                best, idx = d, i
        if idx > 0:
            keep[idx] = True
            stack.extend(((a, idx), (idx, b)))
    return [p for p, k in zip(pts, keep) if k]


def _pair(x: int, y: int) -> str:
    return f"{x}{y}" if y < 0 else f"{x} {y}"


def path_data(
    lines: Iterable[Sequence[Pt]],
    *,
    tol: float = 0.12,
    min_len: float = 0.9,
    unit: int = UNIT,
) -> str:
    """Integer relative path in 1/unit of a pixel, meant for a scaled group."""
    out: list[str] = []
    px = py = 0
    for raw in lines:
        pts = simplify(raw, tol) if len(raw) > 2 else raw
        length = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
        if length < min_len:
            continue
        ints = [(round(x * unit), round(y * unit)) for x, y in pts]
        out.append(("m" if out else "M") + _pair(ints[0][0] - px, ints[0][1] - py))
        px, py = ints[0]
        first = True
        for x, y in ints[1:]:
            if (x, y) == (px, py):
                continue
            seg = _pair(x - px, y - py)
            if first:
                out.append("l" + seg)
                first = False
            else:
                out.append(seg if seg[0] == "-" else " " + seg)
            px, py = x, y
    return "".join(out)


def reach(lines: Iterable[Sequence[Pt]], unit: int = UNIT) -> int:
    """Dash length that covers the longest line, so a stroke draws itself in one sweep."""
    longest = max(sum(math.dist(a, b) for a, b in zip(line, line[1:])) for line in lines)
    return math.ceil(longest * unit / 95) * 100


def join_lines(lines: Iterable[Sequence[Pt]], snap: float = 0.15) -> list[list[Pt]]:
    """Chains polylines that share an end point, which saves a move command each."""
    pool = [list(line) for line in lines if len(line) > 1]

    def key(p: Pt) -> tuple[int, int]:
        return (round(p[0] / snap), round(p[1] / snap))

    ends: dict[tuple[int, int], list[int]] = {}
    for i, line in enumerate(pool):
        ends.setdefault(key(line[0]), []).append(i)
        ends.setdefault(key(line[-1]), []).append(i)
    used = [False] * len(pool)
    out: list[list[Pt]] = []
    for i, line in enumerate(pool):
        if used[i]:
            continue
        used[i] = True
        chain = list(line)
        for _ in range(2):
            while True:
                nxt = next((j for j in ends.get(key(chain[-1]), ()) if not used[j]), None)
                if nxt is None:
                    break
                used[nxt] = True
                other = pool[nxt]
                if key(other[0]) != key(chain[-1]):
                    other = other[::-1]
                chain.extend(other[1:])
            chain.reverse()
        out.append(chain)
    return out


def contour_lines(
    field: Sequence[Sequence[float]],
    level: float,
) -> list[list[Pt]]:
    """Marching squares. Coordinates are (column, row) in grid units."""
    segs: list[list[Pt]] = []
    rows, cols = len(field), len(field[0])
    for j in range(rows - 1):
        top, bot = field[j], field[j + 1]
        for i in range(cols - 1):
            a, b, c, d = top[i], top[i + 1], bot[i + 1], bot[i]
            if min(a, b, c, d) > level or max(a, b, c, d) <= level:
                continue
            hits: list[Pt] = []
            if (a > level) != (b > level):
                hits.append((i + (level - a) / (b - a), float(j)))
            if (b > level) != (c > level):
                hits.append((i + 1.0, j + (level - b) / (c - b)))
            if (d > level) != (c > level):
                hits.append((i + (level - d) / (c - d), j + 1.0))
            if (a > level) != (d > level):
                hits.append((float(i), j + (level - a) / (d - a)))
            if len(hits) == 2:
                segs.append(hits)
            elif len(hits) == 4:
                segs.append([hits[0], hits[3]])
                segs.append([hits[1], hits[2]])
    return join_lines(segs, snap=1e-4)
