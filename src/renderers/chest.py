"""Geometry of the index plate: a medicine chest in cabinet projection. World
units are pixels, y grows upward and z grows toward the viewer."""

from __future__ import annotations

import math
from collections.abc import Callable
from functools import lru_cache

from src.design.scene3d import (
    ObliqueCamera,
    Pt,
    Rect,
    Scene,
    Vec,
    contour_lines,
    fbm,
    hash01,
    join_lines,
    path_data,
)

DX, DY = 0.2, 0.52
CAMERA = ObliqueCamera(0.0, 0.0, 1.0, DX, DY)
Layers = dict[str, str]


def shift(z: float) -> Pt:
    return (z * DX, z * DY)


def _scene(view: Rect) -> Scene:
    return Scene(CAMERA, view, res=2.0, eps=0.0009)


def _pack(scene: Scene) -> Layers:
    return {
        name: path_data(join_lines(lines))
        for name, lines in scene.resolve(0.6).items()
        if lines
    }


def _rect(x0: float, z0: float, x1: float, z1: float) -> list[Pt]:
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def grain(x0: float, y0: float, x1: float, y1: float, seed: int, holes: tuple[Rect, ...], pitch: float = 5.0) -> str:
    """Wood grain: level lines of a stretched noise field with one knot."""
    step = 6.0
    cols, rows = int((x1 - x0) / step) + 1, int((y1 - y0) / 2.0) + 1
    kx = x0 + (x1 - x0) * (0.15 + 0.7 * hash01(seed, 1))
    ky = y0 + (y1 - y0) * (0.2 + 0.6 * hash01(seed, 2))
    field = []
    for j in range(rows):
        y = y0 + (y1 - y0) * j / (rows - 1)
        line = []
        for i in range(cols):
            x = x0 + (x1 - x0) * i / (cols - 1)
            knot = 15.0 * math.exp(-(((x - kx) / 34.0) ** 2) - (((y - ky) / 9.0) ** 2))
            line.append(y - y0 + knot + 16.0 * (fbm(x * 0.006 + seed, y * 0.03, 3, seed) - 0.5))
        field.append(line)
    out: list[list[Pt]] = []
    level = -12.0
    while level < (y1 - y0) + 30.0:
        for chain in contour_lines(field, level):
            run: list[Pt] = []
            for i, j in chain:
                p = (x0 + (x1 - x0) * i / (cols - 1), y0 + (y1 - y0) * j / (rows - 1))
                if any(a <= p[0] <= c and b <= p[1] <= d for a, b, c, d in holes):
                    if len(run) > 1:
                        out.append(run)
                    run = []
                else:
                    run.append(p)
            if len(run) > 1:
                out.append(run)
        level += pitch * (0.7 + 0.6 * hash01(int(level * 10) + 500, seed))
    return path_data(out, tol=0.3, min_len=8.0)


def _bin(scene: Scene, x0: float, x1: float, y: float, pull: float) -> None:
    """The open tray: rim and inner walls behind the front panel."""
    t = 5.0
    scene.line("a", ((x0, y, 0.0), (x0, y, pull)))
    scene.line("a", ((x1, y, 0.0), (x1, y, pull)))
    scene.line("b", ((x0 + t, y, 0.0), (x0 + t, y, pull - t), (x1 - t, y, pull - t), (x1 - t, y, 0.0)))
    scene.face(((x0, y, 0.0), (x0, y, pull), (x0, y - 90.0, pull), (x0, y - 90.0, 0.0)))
    for k in range(1, 7):
        d = y - 9.0 * k
        scene.line("c", ((x0, d, 0.0), (x0, d, pull)))


def crates(scene: Scene, x0: float, x1: float, y: float, pull: float) -> dict[str, Pt]:
    """Packed model crates. One is locked and open at the same time."""
    base = y - 40.0
    anchors: dict[str, Pt] = {}
    widths = (92.0, 74.0, 150.0, 66.0, 84.0, 70.0, 92.0, 60.0)
    x = x0 + 14.0
    for i, w in enumerate(widths):
        if x + w > x1 - 8.0:
            break
        h = 66.0 if i == 2 else 36.0 + 24.0 * hash01(i, 31)
        z0, z1 = 26.0, pull - 22.0 - 14.0 * hash01(i, 32)
        main = i == 2
        layer = "s" if main else "a"
        rect = _rect(x, z0, x + w, z1)
        top = base + h
        scene.box(layer, rect, base, top)
        for k in range(1, 5):
            yy = base + h * k / 5
            scene.line("b" if not main else "s", ((x, yy, z1), (x + w, yy, z1)))
        for edge in (x + 7.0, x + w - 7.0):
            scene.line("b" if not main else "s", ((edge, base, z1), (edge, top, z1)))
        if main:
            lift, back = 46.0, 24.0
            lid = [(x - 2.0, top, z0), (x + w + 2.0, top, z0), (x + w + 2.0, top + lift, z0 + back), (x - 2.0, top + lift, z0 + back)]
            scene.poly("s", lid)
            for k in (1, 2, 3):
                t = k / 4
                scene.line("s", ((x - 2.0, top + lift * t, z0 + back * t), (x + w + 2.0, top + lift * t, z0 + back * t)))
            inner = _rect(x + 5.0, z0 + 4.0, x + w - 5.0, z1 - 5.0)
            scene.line("s", [(a, top, b) for a, b in (*inner, inner[0])])
            cx = x + w / 2
            anchors["lock"] = CAMERA((cx, top - 20.0, z1))[:2]
            anchors["mouth"] = CAMERA((cx, top, (z0 + z1) / 2))[:2]
        else:
            for k in range(1, 4):
                xx = x + w * k / 4
                scene.line("c", ((xx, top, z0), (xx, top, z1)))
            if hash01(i, 33) < 0.6:
                scene.line("b", ((x + 6, top, (z0 + z1) / 2 - 3), (x + w - 6, top, (z0 + z1) / 2 - 3), (x + w - 6, top, (z0 + z1) / 2 + 3), (x + 6, top, (z0 + z1) / 2 + 3), (x + 6, top, (z0 + z1) / 2 - 3)))
        x += w + 12.0
    return anchors


def cards(scene: Scene, x0: float, x1: float, y: float, pull: float) -> dict[str, Pt]:
    """A card index. Three rule cards carry tall tabs."""
    n = 19
    tall = {3: 0, 9: 1, 15: 2}
    span = (x1 - x0 - 40.0) / 5
    anchors: dict[str, Pt] = {}
    for k in range(n):
        z = 8.0 + (pull - 20.0) * k / (n - 1)
        top = y + 3.0 + 3.0 * hash01(k, 42)
        # The tall tabs are wide enough for a technique ID in phone type.
        pos = 0.2 + 1.55 * tall[k] if k in tall else int(hash01(k, 41) * 5)
        a, b = x0 + 20.0 + span * pos, x0 + 20.0 + span * (pos + (1.3 if k in tall else 0.92))
        up = 31.0 if k in tall else 8.0
        pts = [
            (x0 + 14.0, y - 50.0, z), (x1 - 14.0, y - 50.0, z), (x1 - 14.0, top, z), (b, top, z),
            (b - 3.0, top + up, z), (a + 3.0, top + up, z), (a, top, z), (x0 + 14.0, top, z),
        ]
        scene.face((pts[0], pts[1], pts[2], pts[7]))
        scene.face((pts[6], pts[3], pts[4], pts[5]))
        scene.line("s" if k in tall else "b" if k % 3 else "a", [*pts, pts[0]])
        if k in tall:
            anchors[f"tab{tall[k]}"] = CAMERA(((a + b) / 2, top + 11.0, z))[:2]
    return anchors


def scrolls(scene: Scene, x0: float, x1: float, y: float, pull: float) -> dict[str, Pt]:
    """Rolled instructions, stacked end on."""
    r = 11.0
    seg = 14
    rows = ((y - 24.0, 0.0), (y - 5.0, 0.5), (y + 14.0, 1.0), (y + 33.0, 1.5))
    anchors: dict[str, Pt] = {}
    count = int((x1 - x0 - 30.0) / (2 * r))
    for row, (cy, offset) in enumerate(rows):
        for i in range(count - row * 2):
            cx = x0 + 15.0 + r + (i + offset + row * 0.5) * 2 * r
            main = row == 3 and i == (count - 6) // 2
            z1 = pull - 16.0 - 8.0 * hash01(row, i, 51)
            layer = "s" if main else "a"
            ring = [(cx + r * math.cos(2 * math.pi * a / seg), cy + r * math.sin(2 * math.pi * a / seg)) for a in range(seg)]
            front = [(px, py, z1) for px, py in ring]
            back = [(px, py, 12.0) for px, py in ring]
            for a in range(seg):
                b = (a + 1) % seg
                scene.face((front[a], front[b], back[b], back[a]))
            scene.poly(layer, front)
            spiral = []
            for a in range(26):
                rad = r * (1.0 - a / 30.0)
                ang = a * 0.62 + i
                spiral.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang), z1))
            scene.line("s" if main else "b", spiral)
            for ang in (0.367, 1.9, 3.509):
                px, py = cx + r * math.cos(ang), cy + r * math.sin(ang)
                scene.line("c" if ang == 1.9 else layer, ((px, py, z1), (px, py, 12.0)), bias=0.002)
            for band in (0.42 * z1, 0.5 * z1):
                arc = [0.367 + (3.509 - 0.367) * m / 8 for m in range(9)]
                scene.line(
                    "s" if main else "b",
                    [(cx + r * math.cos(t), cy + r * math.sin(t), band) for t in arc],
                    bias=0.002,
                )
            if main:
                anchors["roll"] = CAMERA((cx, cy + r, z1 * 0.6))[:2]
    return anchors


def books(scene: Scene, x0: float, x1: float, y: float, pull: float) -> dict[str, Pt]:
    """Stitched volumes standing in the drawer, one pulled up."""
    x = x0 + 14.0
    i = 0
    anchors: dict[str, Pt] = {}
    while True:
        w = 13.0 + 12.0 * hash01(i, 61)
        if x + w > x1 - 12.0:
            break
        main = i == 8
        top = y + 12.0 + 26.0 * hash01(i, 62) + (18.0 if main else 0.0)
        z1 = pull - 18.0 - 16.0 * hash01(i, 63)
        layer = "s" if main else "a"
        scene.box(layer, _rect(x, 14.0, x + w, z1), y - 50.0, top)
        for k in range(1, 6):
            yy = top - 7.0 * k
            scene.line("s" if main else "b", ((x, yy, z1), (x + w, yy, z1)))
        n = max(2, int(w / 3))
        for k in range(1, n):
            xx = x + w * k / n
            scene.line("c", ((xx, top, 16.0), (xx, top, z1 - 2.0)))
        if main:
            anchors["book"] = CAMERA((x + w / 2, top, z1 / 2))[:2]
        x += w + 1.6
        i += 1
    return anchors


def drum(scene: Scene, x0: float, x1: float, y: float, pull: float) -> dict[str, Pt]:
    """A chart recorder: paper over a drum, quiet trace, one spike."""
    zc, r = pull * 0.46, pull * 0.36
    cy = y - 8.0
    a0, a1 = math.radians(196.0), math.radians(-24.0)
    seg = 22
    arc = [(cy + r * math.sin(a0 + (a1 - a0) * k / seg), zc - r * math.cos(a0 + (a1 - a0) * k / seg) * -1.0) for k in range(seg + 1)]
    xa, xb = x0 + 26.0, x1 - 22.0
    for (ya, za), (yb, zb) in zip(arc, arc[1:]):
        scene.face(((xa, ya, za), (xb, ya, za), (xb, yb, zb), (xa, yb, zb)))
    for x in (xa, xb):
        scene.face([(x, yy, zz) for yy, zz in arc])
        scene.line("a", [(x, yy, zz) for yy, zz in arc])
    n = 34
    for k in range(1, n):
        x = xa + (xb - xa) * k / n
        scene.line("c" if k % 4 else "b", [(x, yy, zz) for yy, zz in arc])
    for k in range(0, seg + 1, 2):
        yy, zz = arc[k]
        scene.line("b", ((xa, yy, zz), (xb, yy, zz)))
    top = max(range(seg + 1), key=lambda k: arc[k][0] * 1.0 - arc[k][1] * DY)
    scene.line("a", ((xa, *arc[top]), (xb, *arc[top])))
    trace: list[Vec] = []
    for k in range(181):
        t = k / 180
        x = xa + 4 + (xb - xa - 8) * t
        bump = 0.05 * (fbm(k * 0.42, 2.0, 3, 71) - 0.5) * 2 - 0.05
        d = abs(t - 0.68)
        if d < 0.03:
            bump += 0.2 * (1 - d / 0.03) * (1 if k % 2 else -1.0)
        pos = 0.56 + bump
        ang = a0 + (a1 - a0) * min(0.98, max(0.02, pos))
        trace.append((x, cy + (r + 0.4) * math.sin(ang), zc + (r + 0.4) * math.cos(ang)))
    scene.line("s", trace, bias=0.012)
    for x in (x0 + 12.0, x1 - 18.0):
        scene.box("a", _rect(x, zc - 9.0, x + 8.0, zc + 9.0), y - 40.0, cy + 8.0)
    k = int(0.68 * 180)
    return {"spike": CAMERA(trace[k])[:2]}


CONTENTS: dict[str, Callable[[Scene, float, float, float, float], dict[str, Pt]]] = {
    "vllm-cve-2026-90553": crates,
    "crowdstrike-kb": cards,
    "cybersec-skills": scrolls,
    "agent-skills-post": books,
    "soc-anomaly-ml": drum,
}


@lru_cache(maxsize=64)
def drawer(item_id: str, x0: float, x1: float, y: float, pull: float) -> tuple[Layers, Layers, dict[str, Pt]]:
    """Returns the tray, its contents and named anchor points."""
    draw = CONTENTS.get(item_id, books)
    view = (x0 - 4.0, y - 92.0, x1 + 40.0, y + pull * DY + 4.0)
    tray = _scene(view)
    _bin(tray, x0, x1, -y, pull)
    goods = _scene(view)
    anchors = draw(goods, x0 + 5.0, x1 - 5.0, -y, pull)
    return _pack(tray), _pack(goods), anchors


def _lathe(scene: Scene, layer: str, cx: float, base: float, z: float, profile: tuple[Pt, ...], rings: tuple[int, ...]) -> None:
    seg = 28
    loops = []
    for r, h in profile:
        loops.append(
            [(cx + r * math.cos(2 * math.pi * a / seg), base + h, z + r * math.sin(2 * math.pi * a / seg)) for a in range(seg)]
        )
    for lo, hi in zip(loops, loops[1:]):
        for a in range(seg):
            b = (a + 1) % seg
            scene.face((lo[a], lo[b], hi[b], hi[a]))
    scene.face(loops[-1])
    scene.line(layer, [*loops[-1], loops[-1][0]], bias=0.003)
    for i in rings:
        scene.line(layer, loops[i][: seg // 2 + 1], bias=0.03)
    left, right = [], []
    for loop in loops:
        flat = [CAMERA(p) for p in loop]
        i0 = min(range(seg), key=lambda k: flat[k][0])
        i1 = max(range(seg), key=lambda k: flat[k][0])
        left.append(loop[i0])
        right.append(loop[i1])
    scene.line(layer, left, bias=0.03)
    scene.line(layer, right, bias=0.03)


@lru_cache(maxsize=4)
def shelf(x0: float, x1: float, y: float) -> Layers:
    """Jars, flasks and a pair of scales on the chest."""
    scene = _scene((0.0, 0.0, 840.0, y + 40.0))
    base = -y
    jar = ((13.0, 0.0), (16.0, 4.0), (16.0, 30.0), (12.0, 36.0), (12.0, 39.0), (14.0, 39.5), (14.0, 44.0), (3.0, 45.0), (3.0, 49.0))
    flask = ((15.0, 0.0), (17.0, 5.0), (15.0, 16.0), (5.0, 32.0), (4.0, 50.0), (6.0, 51.0), (6.0, 53.0))
    pot = ((10.0, 0.0), (20.0, 9.0), (21.0, 16.0), (16.0, 25.0), (11.0, 27.0), (12.0, 30.0), (3.0, 31.0), (3.0, 34.0))
    tall = ((9.0, 0.0), (9.0, 46.0), (6.0, 52.0), (6.0, 56.0), (7.5, 56.5), (7.5, 61.0))
    kinds = (jar, pot, flask, jar, tall, jar, pot, tall, jar, flask, tall, pot, jar)
    x = x0
    i = 0
    while x < x1:
        profile = kinds[i % len(kinds)]
        w = max(r for r, _ in profile)
        cx = x + w
        z = 14.0 + 16.0 * hash01(i, 81)
        grow = 0.92 + 0.22 * hash01(i, 82)
        body = tuple((r * grow, h * grow) for r, h in profile)
        _lathe(scene, "a", cx, base, z, body, tuple(range(0, len(body) - 1, 2)))
        if profile in (jar, tall):
            r = body[2][0] if profile is jar else body[0][0]
            for k in range(1, 5):
                h = (5.0 + 5.0 * k) * grow
                pts = [(cx + r * math.cos(t), base + h, z + r * math.sin(t)) for t in (math.pi * m / 12 for m in range(-1, 12))]
                scene.line("b", pts, bias=0.004)
        x = cx + w + 6.0 + 4.0 * hash01(i, 83)
        i += 1
    return _pack(scene)
