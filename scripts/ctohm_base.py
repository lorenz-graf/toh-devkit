# Base for every cover: the community cTOH-M frame (no-sanding version) from Jolla's toh-designs repo
# (github.com/sailfishos/toh-designs, BSD-3-Clause), laid flat in phone coordinates and cleaned up once, here:
# - its overlapping solids merged into one
# - magnet-ring recess on the inside filled: a solid disc over the whole recess (its walls aren't a true circle around
#   RING_C: inner r 21.78-21.92, outer 28.63-28.77, so a ring-shaped fill left a groove along both walls)
# - empty slots at Jolla's clip positions on the inside filled (2.2 wide, 0.7-1.2 deep, nothing goes in them; user
#   2026-12-04), 0.05 past their walls, up to the inner surface
# - the rib on each long side's inner wall that doesn't fit the phone removed (user 2026-12-04: cut off by hand on every
#   print), replaced by a copy of the plain wall next to it
# Every cover script starts from frame() and only adds its own cuts. Fix the frame here, then rebuild everything with
# ../../rebuild-covers.sh (in hardware/).
# Phone coords: u = mm from the phone's right edge, v = mm from its bottom edge (seen from behind). Model frame = Jolla's
# toh-3d-model: X = -37 + u, Y = -78.8 + v, inside of the cover = +Z; outside face Z -3.0, inner surface Z -1.6.
# Use from another script (any folder):
#   import sys; sys.path.insert(0, "<path to toh-devkit/scripts>"); import ctohm_base as B; cover = B.frame()
import os, Part, FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__))
TOH_DESIGNS = os.environ.get("TOH_DESIGNS", os.path.join(HERE, "..", "..", "3d", "og jolla stuff"))
CTOHM = App.Matrix(-1, 0, 0, -0.23,  0, 0, -1, -78.65,  0, -1, 0, 0,  0, 0, 0, 1)   # cTOH-M source -> model frame
FACE, INNER = -3.0, -1.6
P = lambda u, v, z: App.Vector(-37.0 + u, -78.8 + v, z)

RING_C, RING_R, RING_Z = (37.05, 78.6), (21.85, 28.65), -2.3          # magnet-ring recess, 0.7 deep
CLIP_SLOTS = ((11.1, 19.1, 0.65, 2.85), (46.6, 51.0, 0.65, 2.85),      # bottom edge
              (37.4, 39.6, 5.65, 12.45),                               # next to the contact-board indent
              (12.5, 20.5, 113.15, 115.35),                            # right side, below the camera
              (15.6, 21.2, 154.05, 156.25), (53.4, 59.0, 154.05, 156.25))  # top edge
# (wall u range, rib v range, v where the copied plain wall starts); ribs 0.5 inward, from the plate to 0.3 above the rim
RIBS = (((71.9, 74.5), (136.6, 139.15), 131.0), ((-0.5, 2.1), (134.6, 137.15), 129.5))
RIB_Z = (-1.3, 3.0)

def src(name):
    for sub in ("", "cTOH-M", "jolla"):
        p = os.path.join(TOH_DESIGNS, sub, name)
        if os.path.exists(p): return p
    raise FileNotFoundError(name + " (set TOH_DESIGNS to a clone of github.com/sailfishos/toh-designs)")

def box(u0, u1, v0, v1, z0, z1, r=0.0):
    """Box in phone coords, vertical edges rounded with r."""
    f = Part.Face(Part.makePolygon([P(u0, v0, z0), P(u1, v0, z0), P(u1, v1, z0), P(u0, v1, z0), P(u0, v0, z0)]))
    t = f.extrude(App.Vector(0, 0, z1 - z0))
    return t.makeFillet(r, [e for e in t.Edges if abs(e.tangentAt(e.FirstParameter).normalize().z) > 0.99]) if r else t

def one(shape):
    """removeSplitter + check: valid, exactly one solid."""
    s = shape.removeSplitter()
    assert s.isValid() and len(s.Solids) == 1, (s.isValid(), len(s.Solids))
    return s

def raw_frame():
    """The cTOH-M frame as it comes (overlapping solids), in the model frame. For reference geometry only."""
    return Part.read(src("Optional_Frame-Final1-no sanding.step")).transformGeometry(CTOHM)

def frame():
    """The cleaned-up cTOH-M frame (see the top of this file): one valid solid."""
    s = raw_frame()
    if len(s.Solids) > 1:
        s = s.Solids[0].fuse(s.Solids[1:])
    fills = [Part.makeCylinder(RING_R[1] + 0.5, INNER - RING_Z + 0.2, P(RING_C[0], RING_C[1], RING_Z - 0.2))]  # nothing above INNER there
    fills += [box(u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, FACE + 0.1, INNER) for u0, u1, v0, v1 in CLIP_SLOTS]
    c = s.fuse(fills)
    for (ru0, ru1), (rv0, rv1), src_v in RIBS:
        n = rv1 - rv0
        plain = c.common(box(ru0, ru1, src_v, src_v + n, *RIB_Z))
        mid = c.common(box(ru0, ru1, src_v + n / 2, src_v + n / 2 + 0.01, *RIB_Z))
        assert abs(plain.Volume - mid.Volume * n / 0.01) < 1e-3, "copied wall isn't uniform"
        plain.translate(App.Vector(0, rv0 - src_v, 0))
        c = c.cut(box(ru0, ru1, rv0, rv1, *RIB_Z)).fuse(plain)
    return one(c)
