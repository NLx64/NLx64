"""Geometry of the telemetry plate: hills, walled town, Urahara's shop and the
training ground under it, drawn as one section perspective."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache

from src.design.scene3d import (
    Pt,
    Scene,
    SectionCamera,
    Vec,
    contour_lines,
    fbm,
    hash01,
    smoothstep,
    value_noise,
)

GROUND_Y = 640.0
SCALE = 6.0
VIEW = (0.0, 0.0, 840.0, 1062.0)
CAMERA = SectionCamera(cx=420.0, ground_y=GROUND_Y, scale=SCALE, eye_h=82.0, dist=170.0)

PHI = math.radians(17.0)
EU = (math.cos(PHI), math.sin(PHI))
EV = (-math.sin(PHI), math.cos(PHI))
ORIGIN = (-10.5, 33.0)
PITCH_U, PITCH_V, ROAD = 36.0, 25.0, 5.0
WALL_Z = 226.0
TOWER_XS = tuple(-148.5 + 27.0 * i for i in range(12))
GATE_X = TOWER_XS[7] - 13.5
FLOOR = -50.0
SHAFT_X = -29.0
MAX_MARKS = 700
MAX_OUTPUTS = 8


def _grid(u: float, v: float) -> Pt:
    return (ORIGIN[0] + u * EU[0] + v * EV[0], ORIGIN[1] + u * EU[1] + v * EV[1])


def _ends(x: float) -> float:
    return smoothstep(52.0, 70.0, abs(x))


def _ceiling(x: float) -> float:
    rough = -19.0 - 5.0 * fbm(x * 0.11, 3.1, 4, 5)
    return rough + (-31.0 - rough) * _ends(x)


def _floor_lip(x: float) -> float:
    rough = FLOOR - 1.5 + 2.4 * fbm(x * 0.14, 9.4, 4, 8)
    return rough + (-43.0 - rough) * _ends(x)


def _ridged(x: float, z: float, seed: int) -> float:
    total, amp, weight = 0.0, 1.0, 1.0
    for octave in range(4):
        n = 1.0 - abs(2.0 * value_noise(x, z, seed + octave * 13) - 1.0)
        n *= n
        total += n * amp * weight
        weight = min(1.0, n * 1.6)
        amp *= 0.5
        x, z = x * 2.07 + 5.1, z * 2.07 + 9.7
    return total / 1.6


@lru_cache(maxsize=60000)
def terrain(x: float, z: float) -> float:
    rise = smoothstep(238.0, 350.0, z)
    ridge = _ridged(x * 0.0105 + 2.0, z * 0.0105 + 0.6, 21)
    base = 6.0 + 40.0 * ridge
    peak = 96.0 * math.exp(-(((x - 236.0) / 120.0) ** 2) - (((z - 600.0) / 130.0) ** 2))
    shoulder = 46.0 * math.exp(-(((x - 60.0) / 90.0) ** 2) - (((z - 520.0) / 85.0) ** 2))
    left = 40.0 * math.exp(-(((x + 270.0) / 110.0) ** 2) - (((z - 470.0) / 90.0) ** 2))
    return rise * (base + (peak + shoulder + left) * (0.42 + 0.85 * ridge))


@dataclass
class Building:
    base: list[Pt]
    h: float
    z: float
    gable: bool = False
    roof: list[Vec] = field(default_factory=list)


@dataclass(frozen=True)
class Tally:
    """How a count is drawn: `drawn` marks, each standing for `per` items."""

    drawn: int
    per: int


def tally(count: int, room: int) -> Tally:
    per = max(1, math.ceil(count / room))
    return Tally(count // per, per)


@dataclass(frozen=True)
class Town:
    layers: dict[str, list[list[Pt]]]
    marks: tuple[Pt, ...]
    per_mark: int
    roofs: tuple[tuple[Pt, ...], ...]
    per_roof: int
    route: tuple[Pt, ...]
    tracks: tuple[tuple[str, tuple[tuple[Pt, ...], ...]], ...]
    net: tuple[tuple[Pt, ...], ...]
    kernel_frames: tuple[tuple[str, tuple[tuple[Pt, ...], ...]], ...]
    outputs: tuple[tuple[Pt, ...], ...]
    per_output: int
    lanterns: tuple[Pt, ...]
    peak_top: Pt
    sign: Pt


def _p2(p: Vec) -> Pt:
    q = CAMERA(p)
    return (q[0], q[1])


def _tier(z: float) -> str:
    return "a" if z < 34 else "b" if z < 112 else "c"


def _split(rect: tuple[float, float, float, float], seed: int, out: list) -> None:
    u0, v0, u1, v1 = rect
    w, d = u1 - u0, v1 - v0
    if max(w, d) < 11.0 or (max(w, d) < 14.5 and hash01(seed, 5) < 0.45):
        out.append((rect, seed))
        return
    t = 0.38 + 0.24 * hash01(seed, 1)
    if w > d:
        m = u0 + w * t
        _split((u0, v0, m, v1), seed * 2 + 1, out)
        _split((m, v0, u1, v1), seed * 2 + 2, out)
    else:
        m = v0 + d * t
        _split((u0, v0, u1, m), seed * 2 + 1, out)
        _split((u0, m, u1, v1), seed * 2 + 2, out)


def _town_buildings() -> list[Building]:
    out: list[Building] = []
    for bu in range(-9, 9):
        for bv in range(-4, 12):
            lots: list = []
            u0, v0 = bu * PITCH_U + ROAD / 2, bv * PITCH_V + ROAD / 2
            _split(
                (u0, v0, u0 + PITCH_U - ROAD, v0 + PITCH_V - ROAD),
                (bu + 40) * 1009 + (bv + 40) * 9176,
                out=lots,
            )
            for (a, b, c, d), seed in lots:
                gap = 0.5
                pts = [_grid(a + gap, b + gap), _grid(c - gap, b + gap), _grid(c - gap, d - gap), _grid(a + gap, d - gap)]
                zs = [p[1] for p in pts]
                cx = sum(p[0] for p in pts) / 4
                cz = sum(zs) / 4
                if min(zs) < 34.0 or max(zs) > WALL_Z - 16.0:
                    continue
                if abs(cx) > 72.0 * (cz + 170.0) / 170.0 + 8.0:
                    continue
                if hash01(seed, 9) < 0.07:
                    continue
                r = hash01(seed, 3)
                h = 3.2 + 5.5 * r + (11.0 * hash01(seed, 4) if r > 0.86 else 0.0)
                out.append(Building(pts, h, cz, gable=r < 0.5))
    return out


def _add_building(scene: Scene, b: Building) -> None:
    tier = _tier(b.z)
    if not b.gable:
        scene.box(tier, b.base, 0.0, b.h)
        b.roof = [(x, b.h, z) for x, z in b.base]
        if b.z < 150.0 and b.h > 4.0:
            floors = max(2, int(b.h / 1.9))
            for k in range(1, floors):
                y = b.h * k / floors
                scene.line("c", [(x, y, z) for x, z in (*b.base, b.base[0])])
        if b.z < 135.0 and b.h > 5.0:
            cx = sum(p[0] for p in b.base) / 4
            cz = sum(p[1] for p in b.base) / 4
            inner = [(cx + (x - cx) * 0.8, b.h, cz + (z - cz) * 0.8) for x, z in b.base]
            scene.line("c", [*inner, inner[0]])
            unit = [(cx + (x - cx) * 0.26 + 0.9, cz + (z - cz) * 0.26) for x, z in b.base]
            scene.box("c", unit, b.h, b.h + 1.3)
        return
    p = b.base
    if math.dist(p[0], p[1]) < math.dist(p[1], p[2]):
        p = [p[1], p[2], p[3], p[0]]
    wall = b.h * 0.66
    r0 = ((p[0][0] + p[3][0]) / 2, b.h + 1.0, (p[0][1] + p[3][1]) / 2)
    r1 = ((p[1][0] + p[2][0]) / 2, b.h + 1.0, (p[1][1] + p[2][1]) / 2)
    top = [(x, wall, z) for x, z in p]
    low = [(x, 0.0, z) for x, z in p]
    for i in range(4):
        j = (i + 1) % 4
        scene.face((low[i], low[j], top[j], top[i]))
        scene.line(tier, (low[i], top[i]))
        scene.line(tier, (low[i], low[j]))
    scene.face((top[1], top[2], r1))
    scene.face((top[3], top[0], r0))
    scene.face((top[0], top[1], r1, r0))
    scene.face((top[2], top[3], r0, r1))
    scene.line(tier, (top[0], top[1], r1, r0, top[0]))
    scene.line(tier, (top[2], top[3], r0))
    scene.line(tier, (r1, top[2]))
    b.roof = [top[0], top[1], r1, r0]
    if b.z < 80.0:
        n = max(3, int(math.dist(p[0], p[1]) / 1.7))
        for k in range(1, n):
            t = k / n
            q0 = tuple(top[0][m] + (top[1][m] - top[0][m]) * t for m in range(3))
            q1 = tuple(r0[m] + (r1[m] - r0[m]) * t for m in range(3))
            scene.line("c", (q0, q1))


def _rect(x0: float, z0: float, x1: float, z1: float) -> list[Pt]:
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def _front_block(
    scene: Scene, x0: float, z0: float, x1: float, z1: float, h: float, cols: int, rows: int
) -> None:
    scene.box("a", _rect(x0, z0, x1, z1), 0.0, h)
    for r in range(rows):
        y0 = 1.6 + (h - 2.6) * r / rows
        y1 = y0 + (h - 2.6) / rows * 0.58
        for c in range(cols):
            a = x0 + (x1 - x0) * (c + 0.2) / cols
            b = x0 + (x1 - x0) * (c + 0.8) / cols
            if hash01(r, c, int(x0) + 90) < 0.12:
                continue
            scene.line("b", ((a, y0, z0), (b, y0, z0), (b, y1, z0), (a, y1, z0), (a, y0, z0)))
            if hash01(r, c, int(x1) + 50) < 0.35:
                scene.line("c", (((a + b) / 2, y0, z0), ((a + b) / 2, y1, z0)))
        sx = x1 if (x0 + x1) / 2 < 0 else x0
        scene.line("c", ((sx, y0, z0), (sx, y0, z1)))
        scene.line("c", ((sx, y1, z0), (sx, y1, z1)))
    scene.line("b", ((x0 + 1, h, z0 + 1.2), (x1 - 1, h, z0 + 1.2), (x1 - 1, h, z1 - 1.2), (x0 + 1, h, z1 - 1.2), (x0 + 1, h, z0 + 1.2)))
    mx, mz = x0 + (x1 - x0) * 0.62, (z0 + z1) / 2
    scene.box("b", _rect(mx - 2, mz - 2, mx + 2, mz + 2), h, h + 2.6)
    ring = [(mx - 5 + 1.5 * math.cos(a * math.pi / 8), mz + 1.5 * math.sin(a * math.pi / 8)) for a in range(16)]
    scene.box("b", ring, h + 1.0, h + 3.8, side="none")
    scene.line("a", ((mx + 1, h + 2.6, mz), (mx + 1, h + 9.0, mz)))
    scene.line("b", ((mx - 0.6, h + 7.6, mz), (mx + 2.6, h + 7.6, mz)))
    scene.line("b", ((mx - 0.2, h + 6.2, mz), (mx + 2.2, h + 6.2, mz)))


def _shop(scene: Scene) -> tuple[Pt, list[Pt]]:
    x0, x1, z0, z1 = -44.0, -15.0, 6.0, 24.0

    def roof(rx0: float, rx1: float, ze: float, zr: float, ye: float, yr: float, n: int) -> None:
        e0, e1 = (rx0, ye, ze), (rx1, ye, ze)
        t0, t1 = (rx0 + 1.6, yr, zr), (rx1 - 1.6, yr, zr)
        b0, b1 = (rx0, ye, 2 * zr - ze), (rx1, ye, 2 * zr - ze)
        scene.face((e0, e1, t1, t0))
        scene.face((b0, b1, t1, t0))
        scene.face((e0, t0, b0))
        scene.face((e1, t1, b1))
        scene.line("a", (e0, e1, t1, t0, e0))
        scene.line("a", (e1, b1, t1))
        scene.line("a", (e0, b0, t0))
        scene.face(((rx0, ye - 0.9, ze), (rx1, ye - 0.9, ze), e1, e0))
        scene.line("a", (e0, (rx0, ye - 0.9, ze), (rx1, ye - 0.9, ze), e1))
        for k in range(1, n):
            t = k / n
            a = (rx0 + (rx1 - rx0) * t, ye, ze)
            b = (rx0 + 1.6 + (rx1 - rx0 - 3.2) * t, yr, zr)
            scene.line("b", (a, b))
        scene.line("a", ((rx0 + 1.6, yr + 0.9, zr), (rx1 - 1.6, yr + 0.9, zr), t1))
        scene.line("a", ((rx0 + 1.6, yr + 0.9, zr), t0))
        for s in (0.33, 0.66):
            scene.line(
                "c",
                (
                    (rx0 + 1.6 * s, ye + (yr - ye) * s, ze + (zr - ze) * s),
                    (rx1 - 1.6 * s, ye + (yr - ye) * s, ze + (zr - ze) * s),
                ),
            )

    scene.box("a", _rect(x0, z0, x1, z1), 0.0, 8.4)
    scene.box("a", _rect(x0 + 6, z0 + 5.5, x1 - 6, z1 - 1), 8.4, 16.6)
    roof(x0 - 2.2, x1 + 2.2, z0 - 3.0, z0 + 6.5, 8.2, 12.6, 34)
    roof(x0 + 4.0, x1 - 4.0, z0 + 3.6, z0 + 11.5, 16.6, 21.4, 24)

    zf = z0 + 5.5
    for a, b in ((x0 + 7.4, x0 + 14.0), (x1 - 14.0, x1 - 7.4)):
        scene.line("a", ((a, 13.0, zf), (b, 13.0, zf), (b, 16.0, zf), (a, 16.0, zf), (a, 13.0, zf)))
        for k in range(1, 5):
            x = a + (b - a) * k / 5
            scene.line("b", ((x, 13.0, zf), (x, 16.0, zf)))
        scene.line("b", ((a, 14.5, zf), (b, 14.5, zf)))

    for x in (x0, x0 + 7.0, x1 - 7.0, x1):
        scene.line("a", ((x + 0.35, 0.0, z0), (x + 0.35, 7.3, z0)))
        scene.line("a", ((x - 0.35, 0.0, z0), (x - 0.35, 7.3, z0)))
    for a, b in ((x0 + 0.8, x0 + 6.2), (x1 - 6.2, x1 - 0.8)):
        scene.line("a", ((a, 0.8, z0), (b, 0.8, z0), (b, 6.8, z0), (a, 6.8, z0), (a, 0.8, z0)))
        for k in range(1, 6):
            x = a + (b - a) * k / 6
            scene.line("b", ((x, 0.8, z0), (x, 6.8, z0)))
        for k in range(1, 5):
            y = 0.8 + 6.0 * k / 5
            scene.line("b", ((a, y, z0), (b, y, z0)))
    ex0, ex1 = x0 + 8.0, x1 - 8.0
    scene.line("a", ((ex0, 0.0, z0), (ex0, 7.0, z0), (ex1, 7.0, z0), (ex1, 0.0, z0)))
    for k in range(4):
        a = ex0 + (ex1 - ex0) * k / 4
        b = ex0 + (ex1 - ex0) * (k + 1) / 4
        scene.line("a", ((a + 0.15, 7.0, z0), (a + 0.25, 4.3, z0), (b - 0.25, 4.3, z0), (b - 0.15, 7.0, z0)))
    scene.box("a", _rect(ex0 - 1.5, 2.4, ex1 + 1.5, 6.0), 0.0, 0.7)

    sx0, sx1 = -39.2, -19.8
    scene.poly("a", ((sx0, 9.2, 3.6), (sx1, 9.2, 3.6), (sx1, 13.9, 3.6), (sx0, 13.9, 3.6)))
    scene.knockouts.append((*_p2((sx0 + 0.3, 13.6, 3.6)), *_p2((sx1 - 0.3, 9.5, 3.6))))
    lanterns = [_p2((x, 5.4, 2.9)) for x in (-45.0, -14.0, -41.0, -18.0, -37.0, -22.0, -47.5, -11.5)]
    return _p2(((sx0 + sx1) / 2, 11.55, 3.6)), lanterns


def _wall(scene: Scene, pulse: tuple[int, ...]) -> Pt:
    peak = max(pulse) if pulse else 0
    z0, z1 = WALL_Z - 3.0, WALL_Z + 3.0
    for x0, x1 in ((-190.0, GATE_X - 5.0), (GATE_X + 5.0, 190.0)):
        scene.box("b", _rect(x0, z0, x1, z1), 0.0, 9.0)
        for k in range(1, 3):
            scene.line("c", ((x0, 3.0 * k, z0), (x1, 3.0 * k, z0)))
        n = int((x1 - x0) / 3.4)
        for k in range(n + 1):
            x = x0 + (x1 - x0) * k / n
            scene.line("c", ((x, 9.0, z0), (x, 9.0, z1)))
    gx0, gx1 = GATE_X - 7.0, GATE_X + 7.0
    for a, b in ((gx0, gx0 + 3.0), (gx1 - 3.0, gx1)):
        scene.box("a", _rect(a, z0 - 1, b, z1 + 1), 0.0, 13.0)
    scene.box("a", _rect(gx0 - 2.5, z0 - 2, gx1 + 2.5, z1 + 2), 13.0, 15.6)
    top: Pt = (0.0, 0.0)
    for x, value in zip(TOWER_XS, pulse):
        share = value / peak if peak else 0.0
        h = 11.5 + 40.0 * share
        layer = "peak" if peak and value == peak else "a" if value else "b"
        scene.box(layer, _rect(x - 4.2, z0 - 2.4, x + 4.2, z1 + 2.4), 0.0, h)
        cap = _rect(x - 5.6, z0 - 3.8, x + 5.6, z1 + 3.8)
        scene.box(layer, cap, h, h + 1.6)
        apex = (x, h + 7.0, WALL_Z)
        corners = [(px, h + 1.6, pz) for px, pz in cap]
        for i in range(4):
            scene.face((corners[i], corners[(i + 1) % 4], apex))
            scene.line(layer, (corners[i], apex))
        for k in range(1, int(h / 5.0)):
            scene.line("c" if layer != "peak" else "peak", ((x - 4.2, k * 5.0, z0 - 2.4), (x + 4.2, k * 5.0, z0 - 2.4)))
        if layer == "peak":
            top = _p2(apex)
    for off in (7.0, 9.0, 13.0, 15.0):
        for a, b in ((-190.0, GATE_X - 9.0), (GATE_X + 9.0, 190.0)):
            pts = [(x, 0.0, z0 - off + 1.2 * math.sin(x * 0.11 + off)) for x in _span(a, b, 6.0)]
            scene.line("c", pts)
    return top


def _span(a: float, b: float, step: float) -> list[float]:
    n = max(1, round(abs(b - a) / step))
    return [a + (b - a) * k / n for k in range(n + 1)]


def _hills(scene: Scene) -> None:
    dx, dz = 7.5, 8.5
    cols, rows = 128, 60
    x0, z0 = -476.0, 234.0
    height = [[terrain(x0 + dx * i, z0 + dz * j) for i in range(cols)] for j in range(rows)]
    for j in range(rows):
        za = z0 + dz * j
        half = 74.0 * (za + 170.0) / 170.0 + 12.0
        keep = [i for i in range(cols) if abs(x0 + dx * i) <= half]
        for i in keep[:-1]:
            if j < rows - 1:
                xa = x0 + dx * i
                scene.face(
                    (
                        (xa, height[j][i], za),
                        (xa + dx, height[j][i + 1], za),
                        (xa + dx, height[j + 1][i + 1], za + dz),
                        (xa, height[j + 1][i], za + dz),
                    )
                )
        layer = "h1" if j % 5 == 0 else "h2"
        scene.line(layer, [(x0 + dx * i, height[j][i], za) for i in keep], bias=0.002)


def _poles(scene: Scene) -> None:
    z = 2.6
    xs = (-73.0, -48.6, -12.6, 15.0, 37.6, 72.0)
    heads: list[list[Vec]] = []
    for x in xs:
        scene.box("a", _rect(x - 0.32, z - 0.32, x + 0.32, z + 0.32), 0.0, 17.5)
        row = []
        for y, half in ((16.4, 2.6), (14.6, 2.0)):
            scene.box("a", _rect(x - half, z - 0.25, x + half, z + 0.25), y, y + 0.5)
            for s in (-0.85, 0.85):
                row.append((x + half * s, y + 0.9, z))
                scene.line("a", ((x + half * s, y + 0.5, z), (x + half * s, y + 0.9, z)))
        if hash01(int(x) + 99, 4) < 0.6:
            scene.box("b", _rect(x + 0.4, z - 0.8, x + 2.0, z + 0.8), 10.8, 13.2)
        heads.append(row)
    for left, right in zip(heads, heads[1:]):
        over_shop = left[0][0] < -40.0 < right[0][0]
        for p, q in list(zip(left, right))[: 2 if over_shop else 4]:
            span = q[0] - p[0]
            pts = []
            for k in range(11):
                t = k / 10
                pts.append((p[0] + span * t, p[1] - 0.075 * span * 4 * t * (1 - t), z))
            scene.line("w", pts)


def _trees(scene: Scene) -> None:
    for i in range(420):
        if hash01(i, 131) > 0.55:
            continue
        z = 36.0 + 172.0 * hash01(i, 132)
        half = 72.0 * (z + 170.0) / 170.0
        bu = math.floor(-9 + 18 * hash01(i, 133))
        x, _ = _grid(bu * PITCH_U, 0.0)
        t = (z - ORIGIN[1] - bu * PITCH_U * EU[1]) / EV[1]
        x = ORIGIN[0] + bu * PITCH_U * EU[0] + t * EV[0] + 1.5
        if abs(x) > half:
            continue
        r = 0.9 + 0.7 * hash01(i, 135)
        ring = []
        for a in range(7):
            ang = 2 * math.pi * a / 7
            wob = r * (0.8 + 0.4 * hash01(i, a, 136))
            ring.append((x + wob * math.cos(ang), 1.9 + r + wob * math.sin(ang), z))
        scene.poly("g", ring)
        scene.line("g", ((x, 0.0, z), (x, 1.9, z)))


def _earth(scene: Scene) -> None:
    xs = _span(-72.0, 72.0, 1.5)
    bottom = -72.0
    shaft = (SHAFT_X - 2.6, SHAFT_X + 2.6)
    for a, b in zip(xs, xs[1:]):
        mid = (a + b) / 2
        if not shaft[0] < mid < shaft[1]:
            scene.face(((a, 0.0, 0.0), (b, 0.0, 0.0), (b, _ceiling(b), 0.0), (a, _ceiling(a), 0.0)))
        scene.face(((a, _floor_lip(a), 0.0), (b, _floor_lip(b), 0.0), (b, bottom, 0.0), (a, bottom, 0.0)))
        if abs(mid) > 68.4:
            scene.face(((a, 0.0, 0.0), (b, 0.0, 0.0), (b, bottom, 0.0), (a, bottom, 0.0)))
    scene.line("cut", [(x, 0.0, 0.0) for x in (-72.0, shaft[0])])
    scene.line("cut", [(x, 0.0, 0.0) for x in (shaft[1], 72.0)])
    inside = [x for x in xs if abs(x) <= 68.5]
    left = [x for x in inside if x <= shaft[0]]
    right = [x for x in inside if x >= shaft[1]]
    scene.line("cut", [(x, _ceiling(x), 0.0) for x in left] + [(shaft[0], 0.0, 0.0)])
    scene.line("cut", [(shaft[1], 0.0, 0.0)] + [(x, _ceiling(x), 0.0) for x in right])
    scene.line("cut", [(x, _floor_lip(x), 0.0) for x in inside])
    for side in (-1.0, 1.0):
        x = side * inside[-1]
        lo, hi = _floor_lip(x), _ceiling(x)
        ys = _span(lo, hi, 2.0)
        scene.line(
            "cut",
            [
                (x + side * 1.3 * math.sin(math.pi * k / (len(ys) - 1)) * (0.4 + fbm(y, side, 2, 6)), y, 0.0)
                for k, y in enumerate(ys)
            ],
        )

    for k in range(1, 34):
        y = -1.1 - k * 2.05
        pts: list[Vec] = []
        for x in _span(-71.0, 71.0, 2.0):
            wob = 2.6 * (fbm(x * 0.045 + 7.0, y * 0.05, 3, 44) - 0.5)
            yy = y + wob
            solid = yy > _ceiling(x) + 0.6 or yy < _floor_lip(x) - 0.6 or abs(x) > 68.4
            if solid and (y < FLOOR or not shaft[0] - 0.5 < x < shaft[1] + 0.5):
                pts.append((x, yy, 0.0))
            else:
                if len(pts) > 1:
                    scene.line("s1" if k % 3 == 0 else "s2", pts)
                pts = []
        if len(pts) > 1:
            scene.line("s1" if k % 3 == 0 else "s2", pts)
    for i in range(230):
        x = -70.0 + 140.0 * hash01(i, 71)
        y = -2.0 - 68.0 * hash01(i, 72)
        if not (y > _ceiling(x) + 1.4 or y < _floor_lip(x) - 1.4) or shaft[0] - 1.5 < x < shaft[1] + 1.5:
            continue
        r = 0.3 + 0.55 * hash01(i, 73)
        n = 5
        pts = [
            (x + r * 1.4 * math.cos(a * 2 * math.pi / n + i), y + r * math.sin(a * 2 * math.pi / n + i), 0.0)
            for a in range(n)
        ]
        scene.line("s1", [*pts, pts[0]])


def _cavern(scene: Scene) -> None:
    dx, dz = 3.0, 3.0
    cols, rows = 47, 22
    x0, z0 = -69.0, 0.0

    def floor(x: float, z: float) -> float:
        far = 8.0 * smoothstep(34.0, 62.0, z)
        dune = 4.5 * fbm(x * 0.06, z * 0.08, 4, 61)
        keep = 1.0 - 0.75 * smoothstep(-30.0, -18.0, x) * smoothstep(64.0, 52.0, x) * smoothstep(34.0, 24.0, z)
        return FLOOR - 2.0 + dune * keep + far

    height = [[floor(x0 + dx * i, z0 + dz * j) for i in range(cols)] for j in range(rows)]
    for j in range(rows - 1):
        for i in range(cols - 1):
            xa, za = x0 + dx * i, z0 + dz * j
            scene.face(
                (
                    (xa, height[j][i], za),
                    (xa + dx, height[j][i + 1], za),
                    (xa + dx, height[j + 1][i + 1], za + dz),
                    (xa, height[j + 1][i], za + dz),
                )
            )
    for k in range(26):
        level = FLOOR - 1.8 + k * 0.42
        for line in contour_lines(height, level):
            if len(line) > 5:
                scene.line("h2", [(x0 + dx * i, level, z0 + dz * j) for i, j in line], bias=0.006)

    for i, (cx, cz, r, h) in enumerate(
        (
            (-56.0, 17.0, 5.6, 19.0),
            (-47.5, 27.0, 4.6, 12.0),
            (59.5, 20.0, 5.0, 17.0),
            (50.0, 32.0, 6.0, 9.0),
            (-14.0, 36.0, 5.0, 7.0),
            (22.0, 38.0, 7.0, 6.0),
            (-62.0, 7.0, 3.6, 6.0),
            (63.0, 6.0, 3.2, 7.5),
        )
    ):
        n = 9
        rings: list[list[Vec]] = []
        for level in range(5):
            t = level / 4
            rad = r * (1.18 - 0.38 * t + 0.18 * hash01(i, level, 3))
            rings.append(
                [
                    (
                        cx + rad * (0.82 + 0.36 * hash01(i, a, 7)) * math.cos(2 * math.pi * a / n),
                        FLOOR - 1.5 + (h + 1.5) * t,
                        cz + rad * 0.8 * (0.82 + 0.36 * hash01(i, a, 7)) * math.sin(2 * math.pi * a / n),
                    )
                    for a in range(n)
                ]
            )
        for lo, hi in zip(rings, rings[1:]):
            for a in range(n):
                b = (a + 1) % n
                scene.face((lo[a], lo[b], hi[b], hi[a]))
                if hash01(i, a, 11) < 0.8:
                    scene.line("b", (lo[a], hi[a]))
            scene.line("c", [*hi, hi[0]])
        scene.face(rings[-1])
        scene.line("a", [*rings[-1], rings[-1][0]])

    sx0, sx1 = SHAFT_X - 1.5, SHAFT_X + 1.5
    for x in (sx0, sx1):
        scene.line("a", ((x, 1.0, 0.0), (x, FLOOR + 0.6, 0.0)))
    for k in range(34):
        y = 0.4 - k * 1.48
        scene.line("b", ((sx0, y, 0.0), (sx1, y, 0.0)))


class _Lattice:
    """Feature maps of a small ConvNet as standing panels, turned toward the viewer."""

    TH = math.radians(38.0)
    DIR = (math.cos(TH), math.sin(TH))
    STAGES = (
        (-19.0, 22.0, 12, 1, 0.0),
        (2.5, 17.0, 9, 5, 1.9),
        (25.0, 12.0, 6, 9, 1.35),
    )

    @classmethod
    def at(cls, along: float, side: float, y: float) -> Vec:
        return (along * cls.DIR[0] - side * 0.80 + 4.0, y, 9.5 + along * 0.10 + side * 0.62)

    @classmethod
    def panel(cls, along: float, size: float, u0: float, v0: float, u1: float, v1: float) -> list[Vec]:
        half = size / 2
        base = FLOOR + 2.2
        return [
            cls.at(along, -half + size * u0, base + size * v0),
            cls.at(along, -half + size * u1, base + size * v0),
            cls.at(along, -half + size * u1, base + size * v1),
            cls.at(along, -half + size * u0, base + size * v1),
        ]

    @classmethod
    def draw(cls, scene: Scene) -> None:
        for along, size, cells, depth, gap in cls.STAGES:
            for d in range(depth):
                pos = along + d * gap
                corners = cls.panel(pos, size, 0, 0, 1, 1)
                scene.poly("a", corners)
                front = d == 0
                for k in range(1, cells):
                    t = k / cells
                    if front:
                        q = cls.panel(pos, size, 0, t, 1, t)
                        scene.line("b", (q[0], q[1]))
                        q = cls.panel(pos, size, t, 0, t, 1)
                        scene.line("b", (q[0], q[3]))
        for k, size in ((0, 22.0), (1, 17.0), (2, 12.0)):
            along, _, _, depth, gap = cls.STAGES[k]
            end = along + (depth - 1) * gap
            for s in (-size / 2 - 0.8, size / 2 + 0.8):
                scene.line("b", (cls.at(along - 1.0, s, FLOOR + 1.4), cls.at(end + 1.0, s, FLOOR + 1.4)))

    @classmethod
    def frames(cls) -> tuple[tuple[str, tuple[tuple[Pt, ...], ...]], ...]:
        out = []
        order = [(0, 2), (1, 2), (2, 2), (2, 1), (1, 1), (0, 1), (0, 0), (1, 0), (2, 0)]
        for n, (cu, cv) in enumerate(order):
            polys: list[tuple[Pt, ...]] = []
            prev: list[Vec] | None = None
            spots = ((0, cu, cv), (1, cu, cv), (2, cu, cv))
            for stage, u, v in spots:
                along, size, cells, _, _ = cls.STAGES[stage]
                span = 3 / cells
                u0 = u * (1 - span) / 2
                v0 = v * (1 - span) * 0.3
                u0, v0 = round(u0 * cells) / cells, round(v0 * cells) / cells
                if prev is not None:
                    m = 1 / cells
                    tgt = cls.panel(along, size, u0 + m, v0 + m, u0 + 2 * m, v0 + 2 * m)
                    for a, b in zip(prev, tgt):
                        polys.append((_p2(a), _p2(b)))
                    polys.append(tuple(_p2(p) for p in tgt))
                cur = cls.panel(along, size, u0, v0, u0 + span, v0 + span)
                polys.append(tuple(_p2(p) for p in cur))
                prev = cur
            out.append((f"k{n}", tuple(polys)))
        return tuple(out)


def _head(scene: Scene, lit: int) -> tuple[tuple[Pt, ...], ...]:
    along = 44.5
    base = FLOOR + 1.6
    count = max(6, min(MAX_OUTPUTS + 2, lit + 4))
    boxes: list[tuple[Pt, ...]] = []
    size = 1.7
    last = _Lattice.STAGES[2]
    end = last[0] + (last[3] - 1) * last[4]
    corners = _Lattice.panel(end, last[1], 0, 0, 1, 1)
    for k in range(count):
        y = base + k * 2.4
        o = _Lattice.at(along, 0.0, y)
        rect = _rect(o[0] - size / 2, o[2] - size / 2, o[0] + size / 2, o[2] + size / 2)
        is_lit = k >= count - lit
        scene.box("lit" if is_lit else "a", rect, y, y + size)
        for c in corners:
            scene.line("c", (c, (o[0] - size / 2, y + size / 2, o[2])))
        if is_lit:
            boxes.append(tuple(_p2(p) for p in ((rect[0][0], y, rect[0][1]), (rect[1][0], y, rect[1][1]), (rect[1][0], y + size, rect[1][1]), (rect[0][0], y + size, rect[0][1]))))
    return tuple(boxes)


def _route() -> list[Vec]:
    a = _grid(0.0, 0.0)
    b = _grid(0.0, 3 * PITCH_V)
    c = _grid(2 * PITCH_U, 3 * PITCH_V)
    d = _grid(2 * PITCH_U, 5 * PITCH_V)
    e = _grid(3 * PITCH_U, 5 * PITCH_V)
    t = (WALL_Z - 24.0 - e[1]) / EV[1]
    f = (e[0] + EV[0] * t, e[1] + EV[1] * t)
    pts = [(GATE_X, WALL_Z), (GATE_X, WALL_Z - 24.0), f, e, d, c, b, a, (-10.5, 2.0), (SHAFT_X, 2.0)]
    return [(x, 0.3, z) for x, z in pts]


def _tracks() -> list[tuple[str, list[Vec]]]:
    gate = (GATE_X, WALL_Z + 12.0)
    raw = (
        ("t0", ((-330.0, 520.0), (-250.0, 455.0), (-190.0, 440.0), (-120.0, 372.0), (-70.0, 356.0), (-30.0, 300.0), gate)),
        ("t1", ((236.0, 560.0), (196.0, 500.0), (150.0, 452.0), (120.0, 400.0), (84.0, 352.0), (62.0, 300.0), gate)),
        ("t2", ((330.0, 330.0), (262.0, 318.0), (206.0, 300.0), (160.0, 292.0), (120.0, 268.0), (84.0, 256.0), gate)),
    )
    out = []
    for name, pts in raw:
        line: list[Vec] = []
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            for k in range(12):
                t = k / 12
                x, z = xa + (xb - xa) * t, za + (zb - za) * t
                line.append((x, terrain(x, z) + 0.8, z))
        line.append((gate[0], terrain(*gate) + 0.8, gate[1]))
        out.append((name, line))
    return out


def _net() -> tuple[tuple[Pt, ...], ...]:
    cx, cz = GATE_X, WALL_Z + 24.0
    rings: list[tuple[Pt, ...]] = []
    n = 14
    for r in (7.0, 14.0, 22.0, 31.0):
        pts = []
        for a in range(n + 1):
            ang = 2 * math.pi * a / n + (math.pi / n if r in (14.0, 31.0) else 0.0)
            x, z = cx + r * math.cos(ang), cz + r * 0.9 * math.sin(ang)
            pts.append((x, terrain(x, z) + 1.0, z))
        rings.append(tuple(_p2(p) for p in pts))
    lines = list(rings)
    for lo, hi in zip(rings, rings[1:]):
        for a in range(n):
            lines.append((lo[a], hi[a]))
            lines.append((lo[a], hi[a - 1] if a else hi[n - 1]))
    return tuple(lines)


@lru_cache(maxsize=8)
def build_town(
    pulse: tuple[int, ...],
    starred: int,
    contributions: int,
    studies: int,
    stars: int,
    knockouts: tuple[tuple[float, float, float, float], ...],
) -> Town:
    scene = Scene(CAMERA, VIEW, res=2.0, eps=0.0022)
    scene.knockouts.extend(knockouts)
    _hills(scene)
    peak_top = _wall(scene, pulse)
    buildings = _town_buildings()
    for b in buildings:
        _add_building(scene, b)
    _front_block(scene, -5.0, 5.0, 13.0, 27.0, 27.0, 5, 8)
    _front_block(scene, 17.0, 7.0, 36.0, 26.0, 15.0, 6, 4)
    _front_block(scene, 39.0, 5.0, 52.0, 27.0, 21.0, 4, 6)
    _front_block(scene, 55.0, 6.0, 73.0, 26.0, 12.0, 5, 3)
    _front_block(scene, -70.0, 5.0, -52.0, 27.0, 24.0, 5, 7)
    sign, lanterns = _shop(scene)
    _poles(scene)
    _trees(scene)
    _earth(scene)
    _cavern(scene)
    _Lattice.draw(scene)
    lit = tally(studies, MAX_OUTPUTS)
    outputs = _head(scene, lit.drawn)

    route3 = _route()
    dense: list[Vec] = []
    for p, q in zip(route3, route3[1:]):
        n = max(1, int(math.dist(p, q) / 4.0))
        dense.extend(tuple(p[m] + (q[m] - p[m]) * k / n for m in range(3)) for k in range(n))
    dense.append(route3[-1])
    scene.line("route", dense)
    tracks = _tracks()
    for name, line in tracks:
        scene.line(name, line, bias=0.006)

    layers = scene.resolve()
    layers.pop("none", None)
    seen = [(name, layers.pop(name, [])) for name, _ in tracks]

    marks: list[Pt] = []
    stars_on_hills = tally(starred, MAX_MARKS)
    i = 0
    while len(marks) < stars_on_hills.drawn and i < 24000:
        z = 246.0 + 470.0 * hash01(i, 81) ** 1.25
        half = 72.0 * (z + 170.0) / 170.0
        x = -half + 2 * half * hash01(i, 82)
        i += 1
        q = CAMERA((x, terrain(x, z) + 0.4, z))
        if scene._blocked(q[0], q[1]) or not scene.visible(q[0], q[1], q[2], 0.002):
            continue
        if any(abs(q[0] - m[0]) < 4.6 and abs(q[1] - m[1]) < 3.4 for m in marks):
            continue
        marks.append((q[0], q[1]))

    visible: list[tuple[Pt, ...]] = []
    order = sorted(range(len(buildings)), key=lambda k: hash01(k, 91))
    for k in order:
        b = buildings[k]
        pts = [CAMERA(p) for p in b.roof]
        cx, cy, cw = (sum(p[k] for p in pts) / len(pts) for k in range(3))
        # Corners, not the middle, which a unit on the roof may cover.
        probes = [(cx + (p[0] - cx) * 0.8, cy + (p[1] - cy) * 0.8, cw + (p[2] - cw) * 0.8) for p in pts]
        if all(not scene._blocked(p[0], p[1]) and scene.visible(p[0], p[1], p[2], 0.003) for p in probes):
            visible.append(tuple((p[0], p[1]) for p in pts))
    lit_roofs = tally(contributions, len(visible))

    net = _net()
    return Town(
        layers=layers,
        marks=tuple(marks),
        per_mark=stars_on_hills.per,
        roofs=tuple(visible[: lit_roofs.drawn]),
        per_roof=lit_roofs.per,
        route=tuple(_p2(p) for p in route3),
        tracks=tuple((name, tuple(tuple(run) for run in runs)) for name, runs in seen),
        net=net,
        kernel_frames=_Lattice.frames(),
        outputs=outputs,
        per_output=lit.per,
        lanterns=tuple(lanterns[: min(stars, len(lanterns))]),
        peak_top=peak_top,
        sign=sign,
    )
