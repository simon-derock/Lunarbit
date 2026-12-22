#!/usr/bin/env python3
"""Render the pictures behind the Event Horizon, Dyson Sphere and Collider styles.

    uv run --no-project --with numpy --with scipy --with pillow python scripts/render_scenes.py

Writes frontend/scenes/*.webp, one brightness channel each (frontend/scene.ts colours them with the
theme), and frontend/scenePoints.ts, where the graph's nodes sit in them. Nothing here reads the
graph: the scenes are scenery, drawn from formulas and fixed random seeds. Needs about 3 GB of
memory and a few minutes.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter
from scipy.spatial import cKDTree

W, H, SS = 2160, 1728, 2
UNIT = 640.0  # half the picture's width in graph units; SCENE_HALF_WIDTH in frontend/scene.ts
FRONTEND = Path(__file__).resolve().parent.parent / "frontend"


def lattice(seed, shape):
    return np.random.default_rng(seed).random(shape).astype(np.float32)


def noise2(x, y, seed, py=None):
    """Smooth value noise; y wraps every py cells when given."""
    n = 1024
    g = lattice(seed, (n, n))
    xi = np.floor(x).astype(np.int64)
    yi = np.floor(y).astype(np.int64)
    fx = (x - xi).astype(np.float32)
    fy = (y - yi).astype(np.float32)
    fx = fx * fx * (3 - 2 * fx)
    fy = fy * fy * (3 - 2 * fy)
    m = py or n
    a = g[xi % n, (yi % m)]
    b = g[(xi + 1) % n, (yi % m)]
    c = g[xi % n, ((yi + 1) % m)]
    d = g[(xi + 1) % n, ((yi + 1) % m)]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def down(a, k):
    h, w = a.shape
    return a[: h // k * k, : w // k * k].reshape(h // k, k, w // k, k).mean((1, 3))


def bloom(a, parts):
    out = a.copy()
    for s, w in parts:
        out += w * gaussian_filter(a, s)
    return out


def tone(a, k):
    return 1 - np.exp(-a * k)


def hairlines(f, width):
    """Crisp lines where f crosses a whole number, `width` pixels wide, smoothed where they crowd.

    Where neighbouring lines come closer than about three pixels the pattern fades to its average
    brightness, so the picture never shimmers into moire.
    """
    gy, gx = np.gradient(f)
    step = np.hypot(gx, gy) + 1e-6  # lines per pixel
    d = np.abs((f % 1) - 0.5)
    d = 0.5 - d  # distance to the nearest line, in line spacings
    line = np.exp(-((d / step / width) ** 2))
    clear = np.clip((1 / step - 2.2) / 3, 0, 1)
    return clear * line + (1 - clear) * np.minimum(width * 1.77 * step, 1)


def render_singularity():
    """A Schwarzschild black hole seen almost edge on, the light of its disk bent around it.

    Composed like a film still: one side of the disk blazes as it turns toward the camera, the
    other fades away, its far side arches over the shadow and its underside shows below, all
    around a single razor-thin photon ring in plenty of black.
    """
    # M=1, camera far away. Each ray's orbit depends only on its impact parameter, so orbits are
    # integrated once per b and looked up per pixel.
    HALF = 16.5  # half width in M
    inc = np.radians(84.5)
    roll = np.radians(-4)
    NB, NP = 3000, 1400
    phis = np.linspace(0, 3.6 * np.pi, NP)
    bs = np.linspace(0.02, 40, NB)
    u = np.zeros(NB)
    v = 1 / bs
    h = phis[1] - phis[0]
    T = np.zeros((NB, NP), np.float32)
    dead = np.zeros(NB, bool)

    def f(u):
        return 3 * u * u - u

    for j in range(NP):
        T[:, j] = np.where(dead, 9, u)
        k1u, k1v = v, f(u)
        k2u, k2v = v + h / 2 * k1v, f(u + h / 2 * k1u)
        k3u, k3v = v + h / 2 * k2v, f(u + h / 2 * k2u)
        k4u, k4v = v + h * k3v, f(u + h * k3u)
        u = u + h / 6 * (k1u + 2 * k2u + 2 * k3u + k4u)
        v = v + h / 6 * (k1v + 2 * k2v + 2 * k3v + k4v)
        dead |= (u > 0.5) | (u < 0)
        u = np.where(dead, 0, u)
        v = np.where(dead, 0, v)
    w, hh = W * SS, H * SS
    px = 2 * HALF / w
    X, Y = np.meshgrid((np.arange(w) - w / 2 + 0.5) * px, -(np.arange(hh) - hh / 2 + 0.5) * px)
    X = X.astype(np.float32)
    Y = Y.astype(np.float32)
    c, s = np.cos(-roll), np.sin(-roll)
    X, Y = X * c + Y * s, -X * s + Y * c
    b = np.hypot(X, Y)
    sa = Y / b
    ca = X / b
    img = np.zeros_like(b)
    rng0 = np.random.default_rng(5)
    phi0 = np.arctan2(-np.cos(inc), sa * np.sin(inc))
    phi0 = np.where(phi0 < 0, phi0 + np.pi, phi0)
    RIN, ROUT = 5.2, 18.0
    for k in range(3):
        ph = phi0 + k * np.pi
        U = map_coordinates(
            T,
            [np.clip((b - bs[0]) / (bs[1] - bs[0]), 0, NB - 1), np.clip(ph / h, 0, NP - 1)],
            order=1,
        )
        r = 1 / np.maximum(U, 1e-4)
        ok = ((k == 0) | (b < 13)) & (U > 0) & (U < 0.45) & (r > RIN * 0.8) & (r < ROUT * 1.4)
        # position in the disk plane
        x = r * np.sin(ph) * ca
        y = r * (np.sin(ph) * sa * np.cos(inc) - np.cos(ph) * np.sin(inc))
        psi = np.arctan2(y, x)
        t = (psi / (2 * np.pi)) % 1
        lr = np.log(np.maximum(r, 1))
        sh = t + lr * 0.1  # gas trails a little behind as it falls
        # gas drawn out along its orbit: broad bands, then ever finer streaks inside them
        n1 = noise2(lr * 9, sh * 3, 1, 3)
        n2 = noise2(lr * 34, sh * 5, 2, 5)
        n3 = noise2(lr * 110, sh * 8, 3, 8)
        n4 = noise2(lr * 340, sh * 13, 4, 13)
        n5 = noise2(lr * 900, sh * 21, 6, 21)
        bands = np.clip(n1 * 1.35 - 0.1, 0, 1) ** 0.9
        streak = (0.25 + 1.2 * n2**2) * (0.25 + 1.35 * n3**2) * (0.5 + 0.85 * n4) * (0.8 + 0.3 * n5)
        fa = r * 14 + 1.6 * noise2(lr * 5, sh * 3, 21, 3)
        ha = hairlines(fa, 0.5) * np.clip(noise2(lr * 26, sh * 6, 22, 6) * 1.9 - 0.6, 0, 1) ** 1.2
        fb = r * 37 + 2.4 * noise2(lr * 8, sh * 4, 23, 4)
        hb = hairlines(fb, 0.42) * np.clip(noise2(lr * 48, sh * 9, 24, 9) * 2.1 - 1.0, 0, 1)
        gas = bands * streak + (ha * 0.55 + hb * 0.35) * (0.3 + bands)
        # hottest just outside the inner edge, cooling outward; the rim feathers into wisps
        edge = ROUT * (0.7 + 0.55 * noise2(lr * 4, sh * 11, 9, 11))
        prof = (RIN / r) ** 2.1 * np.clip((r - RIN) / 0.5, 0, 1) ** 0.8
        prof *= np.clip((edge - r) / (ROUT * 0.45), 0, 1) ** 1.6
        em = prof * (gas * 1.25 + 0.05)
        # Doppler beaming: the side turning toward the camera is far brighter, the other fades
        beta = 1 / np.sqrt(np.maximum(r - 2, 1))
        g = np.sqrt(np.clip(1 - 3 / r, 0.02, 1)) / (1 + beta * np.cos(psi) * np.sin(inc))
        img += np.where(ok, em * g**4.2 * [1, 0.72, 0.12][k], 0)
    # the photon ring: a few thin subrings closing in on b = 3 sqrt(3) M, brighter where the disk is
    lean = 0.35 + 0.65 * np.clip(0.5 - 0.5 * ca, 0, 1) ** 1.2
    ring = sum(
        a * np.exp(-(((b - rk) / wk) ** 2))
        for rk, wk, a in (
            (5.2, 0.005, 1.5),
            (5.206, 0.008, 0.9),
            (5.23, 0.05, 0.07),
        )
    )
    # the far side of the frame falls away into the dark
    img *= 0.42 + 0.58 * np.clip(0.62 - X / 15, 0, 1) ** 0.8
    img += ring * lean * 0.9
    # hot clumps riding the brightest gas
    flat = np.clip(img, 0, None).ravel()
    pick = rng0.choice(flat.size, 2500, p=flat**2 / (flat**2).sum())
    clumps = np.zeros(flat.size, np.float32)
    clumps[pick] = rng0.random(2500) ** 3 * 2 + 0.2
    img += gaussian_filter(clumps.reshape(img.shape), 1.0) * 1.2
    # the sky behind, its stars lensed: each pixel sees the sky at b - E^2 / b
    E = 7.4
    beta = np.maximum(b - E * E / b, -60)
    sx_, sy_ = beta * ca, beta * sa
    SKY, DPX = 34.0, 0.012
    n_sky = int(2 * SKY / DPX)
    sky = np.zeros((n_sky, n_sky), np.float32)
    count = 16000
    ix, iy = rng0.integers(0, n_sky, count), rng0.integers(0, n_sky, count)
    sky[iy, ix] = rng0.random(count) ** 8 * 5 + 0.06
    sky = gaussian_filter(sky, 0.7)
    lensed = map_coordinates(sky, [(sy_ + SKY) / DPX, (sx_ + SKY) / DPX], order=1, cval=0)
    sky_img = np.where(b > 5.2, lensed, 0) * 0.6
    del sky, lensed
    a = down(img, SS)
    bb = down(b, SS)
    a = bloom(a * 4.6, [(1.5, 0.16), (6, 0.16), (26, 0.2), (110, 0.3)]) * (
        1 - 0.8 * np.clip((5.1 - bb) / 0.5, 0, 1) * np.clip(1 - gaussian_filter(a, 2) * 40, 0, 1)
    )
    a += bloom(down(sky_img, SS), [(1.2, 0.6)])
    X1, Y1 = np.meshgrid(np.linspace(-1, 1, W), np.linspace(-1, 1, H))
    a *= (
        np.clip((1 - np.abs(X1)) / 0.22, 0, 1) ** 1.2 * np.clip((1 - np.abs(Y1)) / 0.2, 0, 1) ** 1.2
    )
    val = tone(a, 0.95)
    return val.astype(np.float32)


def render_dyson():
    """A half-built shell of plates around a star."""
    HALF = 1.86
    w, h = W * SS, H * SS
    px = 2 * HALF / w
    X, Y = np.meshgrid((np.arange(w) - w / 2 + 0.5) * px, -(np.arange(h) - h / 2 + 0.5) * px)
    X = X.astype(np.float32)
    Y = Y.astype(np.float32)
    R = np.hypot(X, Y)

    def rot(ax, a):
        c, s = np.cos(a), np.sin(a)
        return np.array(
            {
                "x": [[1, 0, 0], [0, c, -s], [0, s, c]],
                "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]],
                "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]],
            }[ax]
        )

    M = rot("z", -0.35) @ rot("x", 0.5) @ rot("y", 0.4)
    N = 1500
    i = np.arange(N) + 0.5
    ph = np.arccos(1 - 2 * i / N)
    th = np.pi * (1 + 5**0.5) * i
    C = np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)] @ M.T
    rng = np.random.default_rng(11)
    smp = rng.normal(size=(400000, 3))
    smp /= np.linalg.norm(smp, axis=1, keepdims=True)  # even the plates out into hexagons
    C = C + rng.normal(0, 0.012, C.shape)
    C /= np.linalg.norm(C, axis=1, keepdims=True)
    for _ in range(70):
        j = cKDTree(C).query(smp, workers=-1)[1]
        C = np.stack([np.bincount(j, smp[:, q], N) for q in range(3)], 1)
        C /= np.linalg.norm(C, axis=1, keepdims=True)
    tree = cKDTree(C)
    opening = np.array([0.42, 0.34, 0.84])
    opening /= np.linalg.norm(opening)
    back = np.array([-0.75, -0.5, 0.3])
    back /= np.linalg.norm(back)
    q = C @ rng.normal(size=(3, 3))
    wob = (
        0.5 * np.sin(5 * q[:, 0] + 1) + 0.35 * np.sin(9 * q[:, 1]) + 0.3 * np.sin(14 * q[:, 2] + 2)
    )
    built = (
        np.degrees(np.arccos(np.clip(C @ opening, -1, 1))) + 15 * wob + rng.normal(0, 5, N)
    ) > 44
    built &= (np.degrees(np.arccos(np.clip(C @ back, -1, 1))) + 10 * wob + rng.normal(0, 5, N)) > 15
    built &= rng.random(N) > 0.035
    ang = rng.random(N) * np.pi
    kind = rng.random(N)
    lit = rng.random(N)

    def h2(a, b, s):
        v = np.sin(a * 127.1 + b * 311.7 + s * 74.7) * 43758.5453
        return v - np.floor(v)

    def shell(sign):
        ok = R < 1
        z = sign * np.sqrt(np.clip(1 - X[ok] ** 2 - Y[ok] ** 2, 0, 1))
        P = np.c_[X[ok], Y[ok], z]
        d, id = tree.query(P, k=2, workers=-1)
        c = id[:, 0]
        F = (d[:, 1] - d[:, 0]).astype(np.float32)
        n = C[c]
        up = np.array([0, 1.0, 0.01])
        e1 = np.cross(np.broadcast_to(up, n.shape), n)
        e1 /= np.linalg.norm(e1, axis=1, keepdims=True) + 1e-9
        e2 = np.cross(n, e1)
        D = P - n
        a, b = (D * e1).sum(1), (D * e2).sum(1)
        ca, sa = np.cos(ang[c]), np.sin(ang[c])
        a, b = a * ca + b * sa, -a * sa + b * ca
        g1 = h2(np.floor(a / 0.011), np.floor(b / 0.018), c)
        g2 = h2(np.floor(a / 0.0048), np.floor(b / 0.0048), c + 9)

        def line(v, s, t):
            return (np.abs(v / s - np.round(v / s)) < t).astype(np.float32)

        seams = np.maximum(line(a, 0.011, 0.07), line(b, 0.018, 0.045))
        return ok, z, c, F, g1, g2, seams, a, b

    img = np.zeros_like(R)
    # star
    A = np.arctan2(Y, X) / (2 * np.pi) % 1
    LR = np.log(np.maximum(R, 0.01))
    fl = noise2(LR * 3, A * 26, 21, 26) * 0.6 + noise2(LR * 7, A * 90, 22, 90) * 0.4
    gr = noise2(X * 46, Y * 46, 23) * 0.5 + noise2(X * 120, Y * 120, 24) * 0.5
    mu = np.sqrt(np.clip(1 - (R / 0.235) ** 2, 0, 1))
    cell = (
        np.abs(
            noise2(
                X * 62 + noise2(X * 34, Y * 34, 31) * 2, Y * 62 + noise2(X * 34, Y * 34, 32) * 2, 33
            )
            - 0.5
        )
        * 2
    )
    star = np.where(
        R < 0.235, (1.0 + 0.5 * mu**0.6) * (0.62 + 0.75 * cell**1.5 + 0.5 * gr), 0
    ) + np.where(
        R >= 0.235,
        np.exp(-(R - 0.235) / 0.028) * 1.5 * (0.35 + 1.1 * fl)
        + np.exp(-(R - 0.235) / 0.16) * 0.62 * (0.05 + 1.7 * fl**2.2),
        0,
    )
    img += star
    # far shell, its inner face lit by the star
    ok, z, c, F, g1, g2, sm, a, b = shell(-1)
    B = built[c]
    lam = 0.35 + 0.65 * np.abs(z)
    inner = (0.07 + 0.17 * g1**2 + 0.08 * g2 + 0.16 * sm) * lam * (0.6 + 0.8 * lit[c])
    frame = np.exp(-((F / 0.0042) ** 2))
    v = np.where(B, inner * np.clip(F / 0.008, 0, 1) + 0.5 * frame * lam, 0.42 * frame * lam)
    s = np.zeros_like(R)
    s[ok] = v
    img += s * (R > 0.235)
    # near shell: dark plates with light leaking through the seams
    ok, z, c, F, g1, g2, sm, a, b = shell(1)
    B = built[c]
    rim = np.exp(-((F / 0.0035) ** 2))
    leak = np.exp(-F / 0.009)
    edge = (1 - z) ** 3
    win = (g2 > 0.972) * (kind[c] > 0.3) * 1.1 + (g2 > 0.9) * (g1 > 0.82) * 0.4
    plate = (
        0.012
        + 0.028 * g1
        + 0.05 * sm * (0.3 + g1)
        + win * (0.25 + 0.75 * lit[c])
        + 0.30 * rim * (0.35 + lit[c])
        + 0.05 * leak
        + edge * 0.16 * (0.4 + g1)
    )
    core = np.hypot(a, b)
    plate += (kind[c] > 0.9) * (
        np.exp(-(((core - 0.016) / 0.0012) ** 2)) * 0.7 + np.exp(-((core / 0.004) ** 2)) * 1.5
    )
    openf = 0.95 * np.exp(-((F / 0.0028) ** 2)) + 0.22 * np.exp(-((F / 0.007) ** 2))
    cur = img[ok]
    img[ok] = np.where(
        B, plate + cur * 0.015, cur * (1 - 0.5 * np.exp(-((F / 0.004) ** 2))) + openf * 0.75
    )
    # open plates' neighbours glow at the torn edge
    nb = tree.query(C, k=7)[1][:, 1:]
    torn = built & (~built[nb]).any(1)
    t = np.zeros_like(R)
    t[ok] = (torn[c] & B) * (0.22 * leak + 0.11 * g1 + 0.25 * rim)
    img += t

    def splat(P, wt, occ=True):
        P = np.asarray(P)
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        wt = np.broadcast_to(wt, len(P)).astype(float).copy()
        if occ:
            wt[(z < 0) & (x * x + y * y < 1)] *= 0.0
        wt *= 0.55 + 0.45 * np.clip(z / 1.5 + 0.5, 0, 1) * 1.2
        fx = x / px + w / 2 - 0.5
        fy = h / 2 - 0.5 - y / px
        x0, y0 = np.floor(fx).astype(int), np.floor(fy).astype(int)
        dx, dy = fx - x0, fy - y0
        out = np.zeros(w * h)
        for ox, wx in ((0, 1 - dx), (1, dx)):
            for oy, wy in ((0, 1 - dy), (1, dy)):
                m = (x0 + ox >= 0) & (x0 + ox < w) & (y0 + oy >= 0) & (y0 + oy < h)
                out += np.bincount((y0[m] + oy) * w + x0[m] + ox, (wt * wx * wy)[m], w * h)
        return out.reshape(h, w)

    def seg(a, b, n):
        t = np.linspace(0, 1, n)[None, :, None]
        return (a[:, None] * (1 - t) + b[:, None] * t).reshape(-1, 3)

    def ring(rad, rotm, ticks, wd, k):
        t = np.linspace(0, 2 * np.pi, 26000, endpoint=False)
        o = np.zeros((h, w))

        def cir(r, z, t):
            return np.c_[np.cos(t) * r, np.sin(t) * r, np.full(len(t), z)] @ rotm.T

        for dr, dz, kk in (
            (0, 0, 1),
            (wd, 0, 0.8),
            (wd * 0.35, 0, 0.3),
            (wd * 0.5, 0.012, 0.45),
            (wd * 1.5, 0, 0.16),
        ):
            o += splat(cir(rad + dr, dz, t), k * kk)
        tt = np.linspace(0, 2 * np.pi, ticks, endpoint=False)
        o += splat(seg(cir(rad, 0, tt), cir(rad + wd, 0, tt), int(wd / px) + 2), k * 0.55)
        o += splat(
            seg(cir(rad, 0, tt), cir(rad + wd, 0, tt + 2 * np.pi / ticks), int(wd / px) + 2),
            k * 0.28,
        )
        t2 = tt[::12]
        o += splat(
            seg(cir(rad - wd * 0.6, 0, t2), cir(rad + wd * 1.9, 0, t2), int(2.5 * wd / px) + 2),
            k * 0.9,
        )
        m = rng.random(240) * 2 * np.pi
        P = cir(rad + wd * rng.random(240), 0, m)
        o += gaussian_filter(splat(P, 14 * k), 1.6)
        return o

    img += (
        ring(1.2, rot("z", -0.42) @ rot("x", 1.24), 720, 0.034, 0.5)
        + ring(1.43, rot("z", -0.42) @ rot("x", 1.24), 960, 0.02, 0.3)
        + ring(1.3, rot("z", 0.5) @ rot("x", 1.36), 600, 0.014, 0.22)
    )
    ids = rng.choice(N, 700, False)
    L = 1.012 + 0.05 * rng.random(700) ** 3 + 0.012
    img += splat(seg(C[ids] * 1.0, C[ids] * L[:, None], 60), 0.16 * (1)) * (R > 0.985)
    a = down(img, SS)
    rr = down(R, SS)
    st = np.zeros_like(a)
    k = 1500
    sx, sy = rng.integers(0, W, k), rng.integers(0, H, k)
    st[sy, sx] = rng.random(k) ** 7 * 0.8 + 0.03
    a += bloom(st, [(0.8, 1.6)]) * (rr > 1.02)
    a = bloom(a * 1.2, [(2, 0.16), (8, 0.11), (30, 0.07), (110, 0.06)])
    X1, Y1 = np.meshgrid(np.linspace(-1, 1, W), np.linspace(-1, 1, H))
    a *= np.clip((1 - np.abs(X1)) / 0.12, 0, 1) * np.clip((1 - np.abs(Y1)) / 0.12, 0, 1)
    val = tone(a, 1.15)
    return val.astype(np.float32), np.c_[C, built]


def render_collider():
    """A particle detector seen down the beam line, at the moment of a collision."""
    HALF = 1.48
    w, h = W * SS, H * SS
    px = 2 * HALF / w
    rng = np.random.default_rng(42)
    X, Y = np.meshgrid((np.arange(w) - w / 2 + 0.5) * px, -(np.arange(h) - h / 2 + 0.5) * px)
    X = X.astype(np.float32)
    Y = Y.astype(np.float32)
    R = np.hypot(X, Y)
    A = (np.arctan2(Y, X) / (2 * np.pi) % 1).astype(np.float32)
    S12 = np.pi / 6
    D = R * np.cos((A * 2 * np.pi + S12 / 2) % S12 - S12 / 2)  # distance in the twelve-sided frame
    TA = R * np.sin((A * 2 * np.pi + S12 / 2) % S12 - S12 / 2)
    SEC = np.floor(A * 12 + 0.5) % 12

    def rnd(a, b, s):
        v = np.sin(a * 12.9898 + b * 78.233 + s * 37.719) * 43758.5453
        return (v - np.floor(v)).astype(np.float32)

    def ln(d, wd):
        return np.exp(-((d / wd) ** 2))

    p = px * 1.1
    img = np.zeros_like(R)

    def band(r0, r1, n, layers, k, seed, gap=0.12, lit=0.93, off=True):
        """Concentric layers of modules: thin outlines, a faint body, a few of them firing."""
        nonlocal img
        q = (R - r0) / (r1 - r0) * layers
        L = np.floor(q)
        f = q - L
        th = (r1 - r0) / layers
        nn = n + np.maximum(L, 0) * (n // 8)
        a = A * nn + (L % 2) * 0.5 * off
        c = np.floor(a)
        g = a - c
        m = (r0 <= R) & (r1 > R)
        v = rnd(c % nn, L, seed)
        de = (
            np.minimum(np.minimum(g, 1 - g) * 2 * np.pi * R / nn, np.minimum(f, 1 - f) * th)
            - gap * th * 0.5
        )
        inside = de > 0
        img += m * np.where(
            inside,
            k * (0.10 + 0.22 * v)
            + k * 1.1 * ln(de, p)
            + k
            * 2.6
            * (v > lit)
            * (0.35 + 0.65 * rnd(np.floor(g * 5), np.floor(f * 3), seed + c % 97)),
            0,
        )

    for r, n in ((0.05, 16), (0.068, 22), (0.088, 30), (0.108, 38)):
        band(r, r + 0.0075, n, 1, 0.62, int(r * 1e4), 0.1, 0.8)
    band(0.14, 0.345, 44, 9, 0.22, 3, 0.34, 0.94)
    band(0.137, 0.348, 11, 1, 0.05, 4, 0, 2, False)
    # crystals: hair-thin wedges, and the energy each one caught
    n = 540
    a = A * n
    c = np.floor(a)
    g = np.abs(a - c - 0.5) * 2
    m = (R > 0.365) & (R < 0.43)
    img += m * (0.05 + 0.17 * ln(1 - g, 0.16) + 0.10 * rnd(c, np.floor((R - 0.365) / 0.011), 8))
    img += ln(R - 0.362, p * 1.3) * 0.8 + ln(R - 0.433, p * 1.3) * 0.5
    band(0.448, 0.585, 72, 11, 0.15, 9, 0.22, 0.955, False)
    for r, k in ((0.443, 0.5), (0.592, 0.6), (0.607, 1.1), (0.642, 1.1), (0.65, 0.4)):
        img += ln(R - r, p * 1.2) * k
    m = (R > 0.607) & (R < 0.642)
    img += m * (
        0.07
        + 0.22 * (np.abs(A * 1440 % 1 - 0.5) > 0.3)
        + 0.15 * ln((R - 0.6245), 0.006) * (1 + np.sin(A * 2 * np.pi * 96))
    )
    # the iron yoke: twelve-sided plates with chambers between them
    for j, (d0, d1) in enumerate(((0.69, 0.755), (0.785, 0.85), (0.88, 0.935), (0.965, 1.01))):
        m = (d0 <= D) & (d1 > D)
        half = D * np.tan(S12 / 2)
        e = np.minimum(np.minimum(D - d0, d1 - D), half - np.abs(TA) - 0.008)
        ins = m & (e > 0)
        u = np.floor(TA / 0.0125)
        z = np.floor((D - d0) / 0.0105)
        v = rnd(u + SEC * 31, z, 20 + j)
        gx = np.abs(TA / 0.0125 % 1 - 0.5)
        gz = np.abs((D - d0) / 0.0105 % 1 - 0.5)
        img += np.where(
            ins,
            0.035
            + 0.07 * v
            + 0.085 * (np.maximum(gx, gz) > 0.43)
            + 0.5 * ln(e, p * 1.2)
            + 0.28 * ln(e - 0.006, p)
            + 0.8 * (v > 0.975) * (np.maximum(gx, gz) < 0.3),
            0,
        )
        m2 = (d1 + 0.006 <= D) & (d1 + 0.024 > D) & (half - np.abs(TA) > 0.03) & (j < 3)
        t = np.abs(TA / 0.0032 % 1 - 0.5)
        img += m2 * (
            0.05 + 0.16 * (t > 0.36) + 0.12 * (rnd(np.floor(TA / 0.034) + SEC * 9, j, 5) > 0.72)
        )
    b = ln(np.abs(np.abs(TA) - D * np.tan(S12 / 2)), p * 1.2) * (D > 0.69) * (D < 1.01) * 0.35
    img += b
    # outer scale and services
    for r, k in ((1.085, 0.5), (1.092, 0.2), (1.16, 0.28)):
        img += ln(R - r, p * 1.1) * k
    for n_, r0, r1, k in (
        (1440, 1.092, 1.101, 0.28),
        (288, 1.092, 1.112, 0.45),
        (72, 1.092, 1.128, 0.7),
    ):
        img += (
            (r0 < R)
            * (r1 > R)
            * (np.abs((A * n_ + 0.5) % 1 - 0.5) * 2 * np.pi * R / n_ < p * 0.8)
            * k
        )
    c = np.floor(A * 720)
    m = (R > 1.135) & (1.135 + 0.021 * rnd(c, 0, 61) ** 1.5 > R)
    img += m * 0.18 * (np.abs(A * 720 % 1 - 0.5) < 0.28)
    c = np.floor(A * 180)
    v = rnd(c, 1, 62)
    m = (R > 1.02) & (R < 1.08) & (v > 0.45)
    img += m * 0.22 * (np.abs(A * 180 % 1 - 0.5) * 2 * np.pi * R / 180 < p * 0.8)

    def splat(x, y, wt):
        fx = x / px + w / 2 - 0.5
        fy = h / 2 - 0.5 - y / px
        x0, y0 = np.floor(fx).astype(int), np.floor(fy).astype(int)
        dx, dy = fx - x0, fy - y0
        wt = np.broadcast_to(wt, x.shape)
        out = np.zeros(w * h)
        for ox, wx in ((0, 1 - dx), (1, dx)):
            for oy, wy in ((0, 1 - dy), (1, dy)):
                m = (x0 + ox >= 0) & (x0 + ox < w) & (y0 + oy >= 0) & (y0 + oy < h)
                out += np.bincount((y0[m] + oy) * w + x0[m] + ox, (wt * wx * wy)[m], w * h)
        return out.reshape(h, w).astype(np.float32)

    layers = [0.054, 0.072, 0.092, 0.112] + [0.14 + 0.205 / 9 * (q + 0.5) for q in range(9)]
    hits = []
    towers = []
    tr = np.zeros((h, w), np.float32)
    np.zeros((h, w), np.float32)

    def track(phi, k, end, wt):
        s = np.linspace(0, end * 1.25, int(end * 1.25 / px * 1.3))
        ang = phi + k * s
        x = np.where(abs(k) < 1e-4, s * np.cos(phi), (np.sin(ang) - np.sin(phi)) / (k + 1e-12))
        y = np.where(abs(k) < 1e-4, s * np.sin(phi), (np.cos(phi) - np.cos(ang)) / (k + 1e-12))
        r = np.hypot(x, y)
        stop = np.argmax(r > end) if (r > end).any() else len(r)
        x, y, r = x[:stop], y[:stop], r[:stop]
        fade = np.clip((r[-1] - r) / 0.03, 0, 1) ** 0.5 if end < 0.5 else 1
        nonlocal tr
        tr += splat(x, y, wt * fade * (0.55 + 0.45 * np.exp(-r / 0.25)))
        for L in layers + ([0.72, 0.82, 0.91, 0.985] if end > 0.9 else []):
            q = np.argmin(abs(r - L))
            if abs(r[q] - L) < 0.004:
                hits.append((x[q], y[q], wt))
        return np.arctan2(y[-1], x[-1]), r[-1]

    jets = [(0.62, 0.17, 30), (0.62 + np.pi + 0.22, 0.2, 26), (2.35, 0.13, 15)]
    for c0, sp, nn in jets:
        for _ in range(nn):
            e, rr = track(c0 + rng.normal(0, sp), rng.normal(0, 1.5), 0.362, rng.uniform(0.5, 1.3))
            towers.append((e, rng.gamma(2, 0.035)))
    for _ in range(80):
        e, rr = track(
            rng.uniform(0, 2 * np.pi),
            rng.choice([-1, 1]) * rng.uniform(1.5, 9),
            0.362,
            rng.uniform(0.22, 0.65),
        )
        if rr > 0.35:
            towers.append((e, rng.gamma(1.4, 0.016)))
    for ph, k in ((1.25, 0.42), (1.25 + 2.75, -0.3), (5.35, 0.5), (2.95, -0.36)):
        track(ph, k, 1.075, 2.3)
    for e, t in towers:
        c = np.round(e / (2 * np.pi) * n) / n
        da = np.abs((A - c + 0.5) % 1 - 0.5) * n
        t = min(t, 0.145)
        img += (
            (da < 0.42)
            * (R > 0.437)
            * (0.437 + t > R)
            * (1.0 - 0.55 * (R - 0.437) / max(t, 0.01))
            * 1.0
        )
    P = np.array(hits)
    dots = splat(P[:, 0], P[:, 1], P[:, 2] * 22)
    img += gaussian_filter(dots, 1.7) * 1.25 + tr * 1.15
    img += 2.2 * np.exp(-((R / 0.011) ** 2)) + 0.7 * np.exp(-R / 0.03) * (
        0.4 + noise2(np.log(R + 0.002) * 2, A * 70, 71, 70) * 1.3
    )
    a = down(img, SS)
    a = bloom(a * 1.4, [(1.8, 0.22), (7, 0.17), (28, 0.13), (110, 0.15)])
    X1, Y1 = np.meshgrid(np.linspace(-1, 1, W), np.linspace(-1, 1, H))
    rr = down(R, SS)
    a *= np.clip((1 - np.abs(X1)) / 0.1, 0, 1) * np.clip((1 - np.abs(Y1)) / 0.06, 0, 1)
    val = tone(a, 1.0)
    return val.astype(np.float32), P


def node_places(hole, cells, hits):
    """Where nodes sit in each scene, in graph units."""
    rng = np.random.default_rng(3)
    N = 480

    def order(c, n, first):
        """Farthest-point order: any first n nodes spread over the whole scene."""
        c = np.asarray(c, float)
        d = np.hypot(*(c - first).T)
        out = []
        for _ in range(min(n, len(c))):
            i = int(np.argmax(d))
            out.append(i)
            d = np.minimum(d, np.hypot(*(c - c[i]).T))
        return c[out]

    res = {}
    a = hole
    y, x = np.mgrid[0:H, 0:W]
    f = gaussian_filter(a, 1.2)
    # on the strands, but clear of the white-hot gas, where a node would show as a smudge
    ridge = (f >= maximum_filter(f, 7) * 0.985) & (f > 0.12) & (gaussian_filter(a, 6) < 0.72)
    X = (x[ridge] - W / 2) / (W / 2)
    Y = (y[ridge] - H / 2) / (W / 2)
    wt = f[ridge] ** 0.7
    keep = (abs(X) < 0.86) & (abs(Y) < 0.70)
    X, Y, wt = X[keep], Y[keep], wt[keep]
    i = rng.choice(len(X), 2600, False, p=wt / wt.sum())
    res["singularity"] = order(np.c_[X[i], Y[i]] * UNIT, N, (0, 0))
    c = cells
    m = c[:, 2] > 0.16
    P = c[m][:, :2] * [1, -1]
    P = P[np.hypot(P[:, 0], P[:, 1]) > 0.27]

    def rot(ax, a):
        k, s = np.cos(a), np.sin(a)
        return np.array(
            {"x": [[1, 0, 0], [0, k, -s], [0, s, k]], "z": [[k, -s, 0], [s, k, 0], [0, 0, 1]]}[ax]
        )

    t = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    rings = []
    for rad, M in (
        (1.217, rot("z", -0.42) @ rot("x", 1.24)),
        (1.44, rot("z", -0.42) @ rot("x", 1.24)),
        (1.307, rot("z", 0.5) @ rot("x", 1.36)),
    ):
        q = np.c_[np.cos(t) * rad, np.sin(t) * rad, t * 0] @ M.T
        q = q[(q[:, 2] > 0) | (np.hypot(q[:, 0], q[:, 1]) > 1.02)]
        rings.append(q[:, :2] * [1, -1])
    res["dyson"] = order(np.r_[P, np.concatenate(rings)] * UNIT / 1.86, N, (0, 0))
    h = hits
    P = h[:, :2] * [1, -1]
    S12 = np.pi / 6
    ch = []
    for d in (0.7225, 0.8175, 0.9075, 0.9875):
        for s in range(12):
            half = d * np.tan(S12 / 2) * 0.82
            for u in np.linspace(-half, half, 5):
                an = s * S12
                ch.append((d * np.cos(an) - u * np.sin(an), d * np.sin(an) + u * np.cos(an)))
    g = [
        (r * np.cos(q), r * np.sin(q))
        for r, n in ((0.6245, 48), (0.516, 40))
        for q in np.linspace(0, 2 * np.pi, n, endpoint=False)
    ]
    P = P[np.hypot(P[:, 0], P[:, 1]) > 0.1]
    inner = order(P, 180, (0, 0))
    outer = order(np.r_[np.array(ch), np.array(g)], 300, (0, 0))
    mix = []
    for k in range(300):
        mix.append(outer[k])
        if k < 180:
            mix.append(inner[k])
    res["collider"] = np.array(mix[:N]) * UNIT / 1.48
    return res


POINTS_HEADER = """\
// Where nodes sit in each rendered scene, as "x y x y ..." in graph units: on the black hole's
// strands, on the sphere's plates and rings, on the collider's hits. The order spreads any first
// n nodes over the whole scene. Generated with the pictures by scripts/render_scenes.py.
export const SCENE_POINTS = {
"""


def main(out: Path = FRONTEND) -> int:
    hole = render_singularity()
    dyson, cells = render_dyson()
    collider, hits = render_collider()
    places = node_places(hole, cells, hits)
    rng = np.random.default_rng(3)
    (out / "scenes").mkdir(parents=True, exist_ok=True)
    for name, picture in (("singularity", hole), ("dyson", dyson), ("collider", collider)):
        # a little noise before rounding keeps the dark gradients from banding
        levels = (picture * 255 + rng.random((H, W)) * 0.9).clip(0, 255).astype(np.uint8)
        # the black hole's hairlines need a finer encoding than the other scenes
        quality = 84 if name == "singularity" else 74
        Image.fromarray(levels).save(out / "scenes" / f"{name}.webp", quality=quality, method=6)
    rows = [
        f'  {name}: "{" ".join(map(str, np.rint(points).astype(int).ravel()))}",'
        for name, points in places.items()
    ]
    (out / "scenePoints.ts").write_text(POINTS_HEADER + "\n".join(rows) + "\n};\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*map(Path, sys.argv[1:2])))
