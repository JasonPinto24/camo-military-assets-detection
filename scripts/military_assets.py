#!/usr/bin/env python3
"""Procedural camouflaged military assets for the forest world: main battle tank, camouflage netting,
netted vehicles and a net-covered supply position.

Built with the same tiny Mesh library as the other targets (Z up, X forward, ground at z = 0, metres).
Nothing here needs Gazebo or ROS, so the geometry can be tested on its own:
    python3 military_assets.py <output_dir>      # writes preview GLBs without any texture assets
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw
from meshlib import Mesh
from forest_assets import cell_uv

PI = math.pi


# ---------------------------------------------------------------- textures
def make_net_texture(path, seed=7, S=512):
    """RGBA camouflage-netting texture: woodland blotches on a diagonal cord lattice plus cloth/leaf scraps.
    Alpha is binary (used with alpha-cutoff), so the holes let the vehicle underneath show through."""
    from gen_assets import tileable_noise, colorize
    rng = np.random.default_rng(seed)
    n = tileable_noise(S, seed, 5)
    q = np.floor(n * 5) / 4.0
    stops = [(0.0, (52, 62, 36)), (0.3, (84, 94, 52)), (0.55, (104, 88, 58)), (0.8, (40, 40, 30)), (1.0, (96, 108, 62))]
    rgb = colorize(q, stops) * (0.9 + 0.2 * rng.random((S, S)))[..., None]
    yy, xx = np.mgrid[0:S, 0:S]
    cord = (((xx + yy) % 16) < 3) | (((xx - yy) % 16) < 3)          # diagonal lattice
    alpha = Image.fromarray((cord * 255).astype(np.uint8), "L")
    dr = ImageDraw.Draw(alpha)
    for _ in range(950):                                             # scraps of cloth / leaves tied to the net
        x, y = rng.uniform(0, S, 2); r = rng.uniform(4, 13)
        for dx in (-S, 0, S):                                        # wrap so the texture tiles
            for dy in (-S, 0, S):
                dr.ellipse([x + dx - r, y + dy - r * 0.6, x + dx + r, y + dy + r * 0.6], fill=255)
    a = np.asarray(alpha)
    out = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), a])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(out, "RGBA").save(path)


# ---------------------------------------------------------------- vehicles
def tank(tex=""):
    """Main battle tank, ~6.6 m hull, 3.3 m wide, 2.6 m to the turret roof, barrel reaching ~5.2 m ahead of the centre."""
    m = Mesh()
    m.material("body", (0.30, 0.33, 0.22), tex)
    m.material("dark", (0.07, 0.07, 0.065))
    m.material("wheel", (0.11, 0.11, 0.10))
    # running gear: two track blocks with road wheels, drive sprocket and idler
    for s in (-1, 1):
        y = s * 1.4
        m.box("dark", (0, y, 0.6), (6.5, 0.8, 1.0), uvscale=2)
        for x in np.linspace(-2.6, 2.4, 7):
            m.cylinder("wheel", (x, y - 0.43, 0.52), (x, y + 0.43, 0.52), 0.43, 0.43, seg=14)
        for x in (-3.3, 3.3):
            m.cylinder("wheel", (x, y - 0.43, 0.7), (x, y + 0.43, 0.7), 0.5, 0.5, seg=14)
        m.box("body", (0, y, 1.14), (6.8, 0.98, 0.1), uvscale=2)    # fender
    # hull and sloped front plate
    m.box("body", (-0.45, 0, 1.25), (5.1, 2.3, 0.9), uvscale=3)
    xf0, xf1, z0, z1, hy = 3.1, 2.1, 0.8, 1.7, 1.15
    m._add("body", [(xf0, -hy, z0), (xf0, hy, z0), (xf1, hy, z1), (xf1, -hy, z1)], [(0, 0), (2, 0), (2, 1), (0, 1)], [[0, 1, 2, 3]])
    m._add("body", [(xf0, hy, z0), (xf1, hy, z0), (xf1, hy, z1)], [(0, 0), (1, 0), (1, 1)], [[0, 1, 2]])
    m._add("body", [(xf0, -hy, z0), (xf1, -hy, z1), (xf1, -hy, z0)], [(0, 0), (1, 1), (1, 0)], [[0, 1, 2]])
    # turret, mantlet, gun, cupola
    m.ellipsoid("body", (-0.2, 0, 2.0), (1.75, 1.35, 0.6), seg=20, rings=10)
    m.box("body", (1.45, 0, 2.05), (0.5, 0.9, 0.5), uvscale=1)
    m.cylinder("body", (1.7, 0, 2.05), (5.2, 0, 2.08), 0.13, 0.11, seg=10)
    m.cylinder("dark", (5.0, 0, 2.07), (5.35, 0, 2.08), 0.15, 0.15, seg=10)            # muzzle brake
    m.cylinder("body", (-0.7, 0.55, 2.5), (-0.7, 0.55, 2.78), 0.32, 0.3, seg=12)
    m.cylinder("dark", (-0.7, 0.55, 2.78), (-0.2, 0.55, 2.86), 0.03, 0.03, seg=6)     # machine gun
    m.box("dark", (-2.9, 0.7, 1.82), (0.5, 0.5, 0.25))                                 # stowage box
    return m


# ---------------------------------------------------------------- netting
def net_sheet(m, cx, cy, hx, hy, z_edge, z_peak, rng, p=0.8, nu=12, nv=9, mat="net", cell=1.5):
    """Add a draped camouflage net (alpha-cutout sheet) with its peak above (cx, cy).
    Returns a function height(x, y) -> z of the sheet, for placing garnish on top."""
    def zf(x, y):
        u, v = (x - cx) / hx, (y - cy) / hy
        k = max(0.0, 1.0 - max(abs(u), abs(v))) ** p
        return z_edge + (z_peak - z_edge) * k
    P, UV, F = [], [], []
    bump = rng.uniform(-0.07, 0.07, (nv + 1, nu + 1))
    for j in range(nv + 1):
        for i in range(nu + 1):
            x = cx - hx + 2 * hx * i / nu; y = cy - hy + 2 * hy * j / nv
            P.append((x, y, zf(x, y) + bump[j, i] * (0 < i < nu and 0 < j < nv)))
            UV.append(((x - cx) / cell, (y - cy) / cell))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            F.append([a, a + 1, a + nu + 2, a + nu + 1])
    m._add(mat, P, UV, F)
    return zf


def garnish(m, zf, cx, cy, hx, hy, rng, n=55, mat="g_leaf"):
    """Leaf / grass cards scattered on a net, as soldiers do."""
    for _ in range(n):
        x, y = cx + rng.uniform(-0.9, 0.9) * hx, cy + rng.uniform(-0.9, 0.9) * hy
        s = rng.uniform(0.5, 0.95)
        m.card(mat, (x, y, zf(x, y) - 0.1), s, s, rng.uniform(0, 2 * PI), rng.uniform(1.1, 1.5), cell_uv(int(rng.integers(0, 4))))


def under_net(vehicle_fn, tex, hx, hy, cx=0.0, z_edge=0.9, z_peak=2.4, seed=4, n_cards=45):
    """A vehicle parked under camouflage netting (the net is the dominant visual cue; the hull shows through the holes)."""
    rng = np.random.default_rng(seed)
    m = vehicle_fn(tex)
    zf = net_sheet(m, cx, 0.0, hx, hy, z_edge, z_peak, rng)
    garnish(m, zf, cx, 0.0, hx, hy, rng, n=n_cards)
    return m


def netting_position(seed=11):
    """Stand-alone camouflage net rigged on a centre pole over a supply dump (crates and pallets) - the 'netting' class.
    From the air it looks very similar to a netted vehicle; only its size and the lack of a hull underneath tell them apart."""
    rng = np.random.default_rng(seed)
    m = Mesh()
    m.material("crate", (0.30, 0.27, 0.18)); m.material("pole", (0.20, 0.16, 0.10))
    for (x, y, rz, s) in ((-0.9, -0.6, 0.2, (1.4, 1.0, 0.9)), (0.7, 0.8, -0.3, (1.2, 1.2, 1.1)), (0.9, -1.0, 0.1, (1.0, 0.8, 0.6)),
                          (-1.0, 1.0, 0.0, (1.5, 0.9, 0.5))):
        m.box("crate", (x, y, s[2] / 2), s, rot_z=rz, uvscale=1)
    hx, hy, ze, zp = 3.6, 2.8, 0.45, 2.7
    m.cylinder("pole", (0, 0, 0), (0, 0, zp), 0.07, 0.06, seg=6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cylinder("pole", (sx * hx, sy * hy, 0), (sx * hx, sy * hy, ze), 0.04, 0.04, seg=5)   # corner stakes
    zf = net_sheet(m, 0.0, 0.0, hx, hy, ze, zp, rng, p=1.0)
    garnish(m, zf, 0.0, 0.0, hx, hy, rng, n=60)
    return m


# ---------------------------------------------------------------- standalone self-test
if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/military_preview"
    os.makedirs(out, exist_ok=True)
    for name, mesh in (("tank", tank("")), ("tank_net", under_net(tank, "", 4.0, 3.0, cx=0.6, z_edge=1.0, z_peak=3.2, seed=5)),
                       ("netting", netting_position())):
        P = np.asarray(mesh.v)
        print(f"{name:10s} verts={len(P):6d} extent x[{P[:,0].min():.1f},{P[:,0].max():.1f}] y[{P[:,1].min():.1f},{P[:,1].max():.1f}] z[{P[:,2].min():.1f},{P[:,2].max():.1f}]")
