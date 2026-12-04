# Shape of the wide camera bump (user, 2026-11-25), shared by every wide-bump cover: the cover's cutout and the closed
# bump. The stock cTOH-M bump made wider: roof outline u 5.7-68.3 (the same 5.7 mm from both long edges; the stock
# bump is off-centre and the phone rocks on it), same 3.2 mm height, the stock bump's camera windows and cavity, the
# same tapered edge (flange) inside the plate; a cone over the flash. It goes into the cover's cutout from the inside,
# then the cover goes on the phone (like the stock bump).
# make_wide_bump.py builds the DevKit's enclosed parts on it (open-back bump + lid, cover with a cable channel); other
# projects use cutout() and closed_bump() directly. Phone coords and model frame as in ctohm_base.py.
# Use: import sys; sys.path.insert(0, "<path to toh-devkit/scripts>"); import wide_bump as W
import math, Part, FreeCAD as App
import ctohm_base as B
P, FACE, INNER = B.P, B.FACE, B.INNER

PHONE_W = 74.0
U_MAX = 68.3                      # stock bump's far edge at the roof
U_MIN = PHONE_W - U_MAX           # 5.7
V0, V1 = 116.25, 151.35           # stock bump's extent along the phone
R = 3.0                           # corner radius of the roof outline
ROOF, BUMP_IN = -6.2, -1.8        # roof, bump's inner end (= phone's back)
FL0, SLOPE = 1.15, 0.92           # tapered edge: offset from the roof outline at the outside face, growth per mm inwards
CLEAR = 0.1                       # cutout clearance per side
FLASH_U, FLASH_V, FLASH_R, CONE = 44.6, 134.0, 3.0, math.radians(25)

def outline(off, z):
    """Roof outline grown by off (rounded rectangle) as a wire at height z (same topology for any off, for lofts)."""
    u0, u1, v0, v1, r = U_MIN - off, U_MAX + off, V0 - off, V1 + off, R + off
    e = [Part.LineSegment(P(u0 + r, v0, z), P(u1 - r, v0, z)),
         Part.ArcOfCircle(Part.Circle(P(u1 - r, v0 + r, z), App.Vector(0, 0, 1), r), -math.pi / 2, 0),
         Part.LineSegment(P(u1, v0 + r, z), P(u1, v1 - r, z)),
         Part.ArcOfCircle(Part.Circle(P(u1 - r, v1 - r, z), App.Vector(0, 0, 1), r), 0, math.pi / 2),
         Part.LineSegment(P(u1 - r, v1, z), P(u0 + r, v1, z)),
         Part.ArcOfCircle(Part.Circle(P(u0 + r, v1 - r, z), App.Vector(0, 0, 1), r), math.pi / 2, math.pi),
         Part.LineSegment(P(u0, v1 - r, z), P(u0, v0 + r, z)),
         Part.ArcOfCircle(Part.Circle(P(u0 + r, v0 + r, z), App.Vector(0, 0, 1), r), math.pi, 3 * math.pi / 2)]
    return Part.Wire(Part.Shape(e).Edges)
flange_off = lambda z: FL0 + (z - FACE) * SLOPE
prism = lambda off, z0, z1: Part.Face(outline(off, z0)).extrude(App.Vector(0, 0, z1 - z0))
loft = lambda z0, z1, extra=0.0: Part.makeLoft([outline(flange_off(z0) + extra, z0), outline(flange_off(z1) + extra, z1)], True, True)
CUT_V = V0 - flange_off(INNER) - CLEAR          # the cutout's lower edge at the inner surface (~113.7)

def cutout():
    """Cut from a cover: the bump's outline + CLEAR, with the same taper, through the plate."""
    return prism(FL0 + CLEAR, FACE - 1.0, FACE).fuse([loft(FACE, INNER, CLEAR), prism(flange_off(INNER) + CLEAR, INNER, INNER + 0.1)])

def flash_cone(r_add=0.0):
    h = BUMP_IN - ROOF + 0.2; r0 = FLASH_R + r_add
    return Part.makeCone(r0, r0 + h * math.tan(CONE), h, P(FLASH_U, FLASH_V, BUMP_IN + 0.1), App.Vector(0, 0, -1))

def closed_bump():
    """The wide bump, closed on the phone side, in phone coords (roof at Z ROOF)."""
    stock = max(Part.read(B.src("2-Bump-Final2_with_integrated_supports.step")).Solids, key=lambda x: x.Volume).transformGeometry(B.CTOHM)
    body = prism(0, ROOF, FACE)
    try:
        body = body.makeFillet(0.3, [e for e in body.Edges if abs(e.BoundBox.ZMax - ROOF) < 1e-6 and abs(e.BoundBox.ZMin - ROOF) < 1e-6])
    except Exception as ex:
        print("roof edge fillet skipped:", ex)
    body = body.fuse(loft(FACE, BUMP_IN))
    def inner_at(z, z0, z1):   # the stock cavity's outline at height z, as a prism z0..z1
        w = min(stock.slice(App.Vector(0, 0, 1), z), key=lambda w: w.BoundBox.DiagonalLength)
        w.translate(App.Vector(0, 0, z0 - z))
        return Part.Face(w).extrude(App.Vector(0, 0, z1 - z0))
    body = body.cut(inner_at(-3.05, ROOF - 1, FACE)).cut(inner_at(-1.85, FACE, BUMP_IN + 1))
    return B.one(body.fuse(stock).cut(flash_cone()))
