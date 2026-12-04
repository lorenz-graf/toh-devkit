# Generic wide-bump cover, wide camera bump and its lid (user, 2026-11-25), into model/enclosed-wide-bump/ (the stock-bump
# parts are in model/breadboard-default-bump/). Generic: no project-specific parts (projects add theirs on top, e.g. ../toh-ir).
# - model/enclosed-wide-bump/ctohm-bump.step|stl: the closed wide bump (wide_bump.py) opened on the phone side; roof outline
#   u 5.7-68.3 (the same 5.7 mm from both long edges; the stock bump is off-centre and the phone rocks on it), same
#   3.2 mm height, camera windows and cavity, same tapered edge; a cone over the flash. It goes into the cover's cutout
#   from the inside, then the cover goes on the phone (like the stock bump). STL: roof down on the bed, no supports.
#   Its back (phone side) is OPEN: a compartment u 6.9-47.5 x v 117.45-150.15, 2.8 high, in the wide part; the flash
#   tube stays closed (pillar); a 6.5 mm wire passage under its lower edge, in line with the cover's cable channel.
# - model/enclosed-wide-bump/ctohm-lid.step|stl: closes the compartment, 0.8 thick, snaps into a rebate (beads r 0.3 on its long
#   edges), flush with the bump's inner face (the phone also holds it); 6.5 mm wire notch at the channel. Print flat.
# - model/enclosed-wide-bump/ctohm-cover.step|stl: the cleaned-up cTOH-M frame (ctohm_base.py) with the wide cutout (same
#   taper as the stock opening, 0.1 mm clearance), a blind pocket under the contact board's wire
#   pads (solder joints, ID resistor) and a cable channel from there straight up to the cutout: 6.5 wide (4 wires of
#   1.5 mm side by side), 1.0 deep (floor 0.4). Print the
#   outside face down.
# Phone coords: u = mm from the phone's right edge, v = mm from its bottom edge (seen from behind). Model frame =
# Jolla's toh-3d-model: X = -37 + u, Y = -78.8 + v, inside of the cover = +Z, outside face Z -3.0, inner surface -1.6.
# Run from this folder: freecadcmd -c "exec(open('make_wide_bump.py').read())"
import os, math, Part, MeshPart, Mesh, FreeCAD as App
REPO = os.path.dirname(os.getcwd())
assert os.path.exists(os.path.join(REPO, "ID-modes.md")), "run from the scripts/ folder"
import sys; sys.path.insert(0, os.getcwd()); import ctohm_base as B, wide_bump as W   # cleaned-up frame, wide bump shape
OUT = os.path.join(REPO, "model", "enclosed-wide-bump"); os.makedirs(os.path.join(OUT, "step"), exist_ok=True)   # STLs; STEPs in step/
P, box, one, FACE, INNER = B.P, B.box, B.one, B.FACE, B.INNER
ROOF, BUMP_IN, V0, U_MIN, U_MAX = W.ROOF, W.BUMP_IN, W.V0, W.U_MIN, W.U_MAX
FLASH_U, FLASH_V, FLASH_R, CONE, flash_cone = W.FLASH_U, W.FLASH_V, W.FLASH_R, W.CONE, W.flash_cone

# --- cover ---
CHANNEL_U, CHANNEL_D = (25.25, 31.75), 1.0                    # 6.5 wide: 4 wires x 1.5 + 0.5
POCKET_U, POCKET_V, POCKET_Z = (25.0, 34.0), (9.5, 14.5), -2.7  # blind pocket under the wire pads (floor 0.3)
# --- open back: compartment + lid ---
ROOF_T, LID_T, REB, LID_CLEAR = 0.8, 0.8, 0.6, 0.1
CAV = (6.9, 47.5, 117.45, 150.15)
Z_CAV0, Z_LID0 = ROOF + ROOF_T, BUMP_IN - LID_T     # -5.4, -2.6
SNAP_U, SNAP_R, SNAP_Z = (20.0, 35.0), 0.3, BUMP_IN - LID_T / 2
NOTCH_D = 2.0                                       # wire notch depth into the lid (its u range = the channel)

def write(shape, name, bed=False, ld=0.02):
    shape.exportStep(os.path.join(OUT, "step", name + ".step"))
    p = shape.copy()
    if bed: p.translate(App.Vector(0, 0, -p.BoundBox.ZMin))
    f = os.path.join(OUT, name + ".stl"); MeshPart.meshFromShape(Shape=p, LinearDeflection=ld, AngularDeflection=0.1 if ld < 0.02 else 0.15).write(f)
    m = Mesh.Mesh(f); print(name + ".stl", "solid", m.isSolid(), "nonmanifold", m.hasNonManifolds(), "components", m.countComponents())

# --- bump: the closed wide bump (wide_bump.py), opened on the phone side ---
bump = W.closed_bump()
# open back: compartment + lid seat, snap grooves, flash pillar, wire passage
u0, u1, v0, v1 = CAV
space = box(u0, u1, v0, v1, Z_CAV0, Z_LID0 + 0.01, r=1.5).fuse(box(u0 - REB, u1 + REB, v0 - REB, v1 + REB, Z_LID0, BUMP_IN + 0.5, r=1.5 + REB))
grooves = [box(SNAP_U[0], SNAP_U[1], v - SNAP_R - 0.05, v + SNAP_R + 0.05, SNAP_Z - SNAP_R - 0.05, SNAP_Z + SNAP_R + 0.05) for v in (v0 - REB, v1 + REB)]
pillar = flash_cone(1.0).common(box(u0 - REB, u1 + REB, v0, v1, Z_CAV0 - 0.1, BUMP_IN, 0))
bump = bump.cut(space.fuse(grooves)).fuse(pillar).cut(flash_cone())
bump = one(bump.cut(box(CHANNEL_U[0], CHANNEL_U[1], V0 - 5.0, v0 - REB + 0.5, Z_LID0, BUMP_IN + 0.5)))
lid = box(u0 - REB + LID_CLEAR, u1 + REB - LID_CLEAR, v0 - REB + LID_CLEAR, v1 + REB - LID_CLEAR, Z_LID0, BUMP_IN, r=1.5 + REB - LID_CLEAR)
lid = lid.cut(Part.makeCylinder(FLASH_R + 1.0 + math.tan(CONE) * LID_T + 0.2, 2, P(FLASH_U, FLASH_V, Z_LID0 - 0.5)))
for v in (v0 - REB + LID_CLEAR, v1 + REB - LID_CLEAR):
    lid = lid.fuse(Part.makeCylinder(SNAP_R, SNAP_U[1] - SNAP_U[0] - 2, P(SNAP_U[0] + 1, v, SNAP_Z), App.Vector(1, 0, 0)))
lid = one(lid.cut(box(CHANNEL_U[0], CHANNEL_U[1], v0 - REB - 1, v0 - REB + LID_CLEAR + NOTCH_D, Z_LID0 - 1, BUMP_IN + 1)))  # after the beads

# --- cover ---
cut_v = W.CUT_V                                  # the cutout's lower edge at the inner surface (~113.7)
cover = B.frame().cut(W.cutout())                # ring, clip slots and ribs: done in ctohm_base.py
cover = cover.cut(box(POCKET_U[0], POCKET_U[1], POCKET_V[0], POCKET_V[1], POCKET_Z, INNER + 1.0, r=1.0))
cover = one(cover.cut(box(CHANNEL_U[0], CHANNEL_U[1], POCKET_V[1] - 1, cut_v + 1, INNER - CHANNEL_D, INNER + 1.0, r=0.5)))

print("bump u %.2f-%.2f, roof %.1f above the outside face; channel u %.2f-%.2f v %.1f-%.1f, %.1f deep" %
      (U_MIN, U_MAX, FACE - ROOF, CHANNEL_U[0], CHANNEL_U[1], POCKET_V[1], cut_v, CHANNEL_D))
print("CHECK overlap bump/cover %.3f, lid/cover %.3f, bump/lid %.3f mm3" % (bump.common(cover).Volume, lid.common(cover).Volume, bump.common(lid).Volume))
path = box(CHANNEL_U[0] + 0.3, CHANNEL_U[1] - 0.3, POCKET_V[1], v0 + 1.0, Z_LID0 + 0.1, BUMP_IN - 0.1)   # wire path, 0.6 high
print("CHECK wire path channel -> passage -> lid notch -> compartment blocked by: cover %.3f, bump %.3f, lid %.3f mm3" %
      (path.common(cover).Volume, path.common(bump).Volume, path.common(lid).Volume))
write(bump, "ctohm-bump", bed=True)     # roof (lowest Z) on the bed
write(lid, "ctohm-lid", bed=True)       # flat
write(cover, "ctohm-cover", ld=0.01)    # outside face at Z -3.0, as the other covers
