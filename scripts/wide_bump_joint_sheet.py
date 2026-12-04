# Overview of the joint between the wide bump and the cover (wide_bump.py: lap joint + snap beads), from the built
# enclosed parts: where it runs (top view) and cross-sections through the long side and through a bead.
# Run from this folder after make_wide_bump.py: freecadcmd -c "exec(open('wide_bump_joint_sheet.py').read())"
import os, sys, Part, FreeCAD as App
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
REPO = os.path.dirname(os.getcwd())
assert os.path.exists(os.path.join(REPO, "ID-modes.md")), "run from the scripts/ folder"
sys.path.insert(0, os.getcwd()); import ctohm_base as B, wide_bump as W
M = os.path.join(REPO, "model", "enclosed-wide-bump", "step")
cover, bump = Part.read(os.path.join(M, "ctohm-cover.step")), Part.read(os.path.join(M, "ctohm-bump.step"))

def section(shape, axis, val, lo, hi):
    n = App.Vector(1, 0, 0) if axis == "u" else App.Vector(0, 1, 0)
    polys = []
    for w in shape.slice(n, (-37.0 + val) if axis == "u" else (-78.8 + val)):
        xy = [((p.y + 78.8) if axis == "u" else (p.x + 37.0), p.z) for p in w.discretize(Distance=0.02)]
        if any(lo <= x <= hi for x, _ in xy): polys.append(xy)
    return polys
BEAD_U = sum(W.SNAP_U[0]) / 2
cuts = [("long side, cut at v 134: ledge 0.6 thick in a 0.6 deep rebate\n(plate under it 0.8), flush with the inner surface: the phone presses it flat", "v", 134.0, (-0.3, 11), "u (mm from the phone's right edge)", False),
        ("top edge, cut at u %.0f, through a snap bead (r 0.3):\nit clicks into a groove in the rebate wall, so the bump stays in" % BEAD_U, "u", BEAD_U, (146, 157.5), "v (mm from the phone's bottom edge)", True),
        ("top edge, cut at u 37: no joint between u %.0f and %.0f:\nroom for parts at the top edge (e.g. the IR LED and receiver)" % W.TOP_FREE, "u", 37.0, (146, 157.5), "v (mm from the phone's bottom edge)", True)]
fig = plt.figure(figsize=(17, 11), dpi=110, layout="constrained")
gs = fig.add_gridspec(3, 2, width_ratios=[1, 1.1])
pl = fig.add_subplot(gs[:, 0])
ol = lambda off: [(p.x + 37, p.y + 78.8) for p in W.outline(off, 0).discretize(Distance=0.2)]
pl.add_patch(Rectangle((0, 100), 74, 57.5, facecolor="#e4e6ea", edgecolor="#555"))
reb = ol(W.EDGE + W.LAP)
pl.fill([p[0] for p in reb], [p[1] for p in reb], color="#7da7e0", label="rebate in the cover = ledge on the bump (0.6 deep)")
cut = ol(W.EDGE)
pl.fill([p[0] for p in cut], [p[1] for p in cut], color="white")
pl.add_patch(Rectangle((W.TOP_FREE[0], W.V1 + W.EDGE), W.TOP_FREE[1] - W.TOP_FREE[0], W.LAP + 0.2,facecolor="#e4e6ea", edgecolor="none", label="no joint (top edge, u %.0f-%.0f)" % W.TOP_FREE))
roof = ol(0)
pl.plot([p[0] for p in roof], [p[1] for p in roof], color="#e8954a", lw=2, label="bump roof outline")
for u0, u1 in W.SNAP_U:
    for v in (W.V0 - W.EDGE - W.LAP, W.V1 + W.EDGE + W.LAP):
        pl.plot([u0, u1], [v, v], color="#c02050", lw=5, solid_capstyle="butt")
pl.plot([], [], color="#c02050", lw=5, label="snap beads (12 mm, r 0.3)")
pl.axhline(134, color="#333", ls=":", lw=1); pl.text(60, 134.6, "cut v 134", fontsize=9)
for u in (BEAD_U, 37.0):
    pl.axvline(u, color="#333", ls=":", lw=1); pl.text(u - 0.5, 101, "cut u %.0f" % u, fontsize=9)
pl.set_xlim(76, -2); pl.set_ylim(100, 158.5); pl.set_aspect("equal")
pl.set_xlabel("u (mm from the phone's right edge), seen from behind", fontsize=10); pl.set_ylabel("v (mm from the bottom edge)", fontsize=10)
pl.set_title("Where it runs (top part of the phone)", fontsize=12, fontweight="bold", loc="left")
pl.legend(loc="upper center", fontsize=10, bbox_to_anchor=(0.5, -0.07)); pl.tick_params(labelsize=9)
for i, (title, axis, val, xl, xlab, inv) in enumerate(cuts):
    a = fig.add_subplot(gs[i, 1])
    for shape, col in ((cover, "#9aa0a8"), (bump, "#e8954a")):
        for poly in section(shape, axis, val, *xl):
            a.add_patch(Polygon(poly, closed=True, facecolor=col, edgecolor="#333", lw=0.6))
    a.axhline(B.INNER, color="#2060c0", ls="--", lw=1.2)
    a.text(xl[1] - 0.2 if inv else xl[0] + 0.2, -1.45, "phone's back (cover's inner surface, Z -1.6)", color="#2060c0", fontsize=9)
    a.set_xlim(*xl); a.set_ylim(-6.5, 0.5); a.set_aspect("equal")
    if inv: a.invert_xaxis()
    a.set_title(title, fontsize=10.5, fontweight="bold", loc="left")
    a.set_xlabel(xlab, fontsize=9); a.set_ylabel("Z (mm), outside face at -3.0", fontsize=9); a.tick_params(labelsize=8); a.grid(True, lw=0.3, alpha=0.5)
fig.suptitle("Wide bump <-> cover joint: lap joint + snap beads (wide_bump.py)   grey = cover, orange = bump", fontsize=14, fontweight="bold")
out = os.path.join(REPO, "renders", "wide-bump-joint.png")
fig.savefig(out); print("wrote", out)
