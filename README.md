# TOH DevKit

Breadboard dev cover for The Other Half (TOH) connector of the Jolla Phone 2026.

> [!WARNING]
> **Work in progress, only partly tested.** One unit is built and works in DEV mode (6.2 kΩ ID): the phone detects it, switches 5 V on, and an app on the phone switches two LEDs on the RP2040 over I²C. CHIP mode (10 kΩ ID, the RP2040 acting as the memory chip) works too since firmware 0.5. Modules are separate projects (e.g. [TOH IR Remote](https://github.com/lorenz-graf/toh-ir-remote)), and the firmware has known issues (see [firmware/README.md](firmware/README.md)). The designs are based on Jolla's models, the official spec and measurements, but expect mistakes. Use at your own risk, and check fit and voltages with a multimeter before putting anything on your phone.

A 3D-printed back cover ("The Other Half", TOH) for the Jolla Phone 2026 (`jp2601`) that brings the phone's 7 TOH contacts out to a mini breadboard on the back of the phone, for prototyping covers with a microcontroller (RP2040-Zero) and plug-in modules (IR, sub-GHz, LoRa, RFID, …).

**Status (2026-11-20):** first unit printed and assembled (contact board v2, breakout v2). The phone detects it in DEV mode (see First test), and the whole chain works: phone app → helper service → symbiosis → TOH bus → RP2040 → LEDs.

| | | |
|---|---|---|
| <img src="media/devkit-hand-front.jpg" width="220" alt="TOH DevKit on the phone, both LEDs on"> | <img src="media/devkit-hand-angle.jpg" width="220" alt="TOH DevKit from an angle"> | <img src="media/app-screenshot.png" width="150" alt="TOH DevKit app"> |
| on the phone: RGB LED and the green LED on GP14 | breakout board and the wires from the slot | the app: GP14 LED + colour field |

TOH spec (pins, ID resistors, memory chip format): https://docs.sailfishos.org/Develop/Hardware/JP2601-TOH/. Phone-side daemon: [symbiosis](https://github.com/sailfishos/symbiosis).

![Dev cover model](renders/dev-cover.png)

## Overview

```
 phone spring pins
        │
 [contact board]  in the cover's indent, gold pads toward the phone   (pcb/contact/)
        │  6 thin wires through a 9 × 3 mm slot in the cover
 [breakout board] on a mini breadboard stuck to the outside of the cover   (pcb/breakout/)
        │  6-pin header: 5V GND SDA SCL INT ID
 [RP2040-Zero + modules] on the breadboard
```

- **Cover** (`model/breadboard-default-bump/`): the community **cTOH-M** frame from Jolla's [toh-designs](https://github.com/sailfishos/toh-designs) repo, laid flat for printing, plus the wire slot. The frame already has an indent for a contact board. Cleaned up for the phone: one rib on each long side's inner wall (about 137 mm from the bottom edge) is removed (it didn't fit the phone and had to be cut off after every print), and the magnet-ring recess and the empty clip slots on the inside are filled
- **Contact board:** 0.6 mm thick, meant to sit flush in the indent. 7 gold pads should touch the phone's pins; vias carry the signals to wire pads on the other side, right above the slot
- **Breakout board:** takes the wires, sets the cover's ID, ties INT to GND, protects the phone from USB backfeed, and gives the breadboard a clean 6-pin header

## The phone's TOH connector (from the spec)

7 spring pins on the phone (lower right of the back, 2.90 mm pitch, rows of 4 and 3). The cover only needs flat pads.

| Pin | Signal | What it does | Rules |
|---|---|---|---|
| 1 | VIN | power *into* the phone (5–9 V, max 1 A; charges it) | **never connect on this cover** |
| 2 | GND | ground | |
| 3 | ID | resistor to GND tells the phone what kind of cover this is | never tie to 3.3 V/5 V |
| 4 | INT | pulled up to 1.8 V by the phone; the cover pulls it low = "attached" | never drive high |
| 5 | SCL | I²C clock, 3.3 V, 400 kHz | the phone has the pull-ups: none on the cover |
| 6 | SDA | I²C data, 3.3 V | same |
| 7 | 5V OUT | the cover's only power supply, 5 V, max 1 A, switched by the phone | |

What happens on attach (from the spec and symbiosis; both IDs verified on the first unit): INT goes low → the phone switches 5 V on → reads the ID resistor through an ADC → with 6.2 kΩ (development ID) it uses vendor/product `0000/0000` and keeps 5 V on; with 10 kΩ it waits 100 ms and reads a memory chip at I²C 0x50. INT going high again counts as "cover removed".

## Contact board ([pcb/contact/](pcb/contact/))

![Contact board check image](renders/pcb-check.png)

- 2 layers, **0.6 mm**, **ENIG** (gold; tin or OSP would oxidise under the spring pins). 27.1 × 10.45 mm, L-shaped = the cTOH-M indent minus 0.2 mm on every side
- **Phone side:** 7 round pads, 2.3 mm (same size as on Jolla's Inari Blue cover), at the pin positions. **Pin 1 is the square pad.** Nothing else on this side but traces under solder mask and covered vias, so it stays flat
- **Cover side:** 7 square wire pads over the slot, labelled; readable from outside through the slot:
  ```
  top row:     5V   SCL   ID   VIN
  bottom row:    GND   INT   SDA
  ```
- **Power lines** (VIN, GND, 5V) are 0.5 mm wide with 1.2 mm wire pads: on paper about 1 A with only a few degrees of warming (calculated, not tested). The board is meant for every cover project, including battery covers that charge the phone through VIN. Signals are 0.2 mm
- **On this dev cover leave the VIN pad unconnected**

## Breakout board ([pcb/breakout/](pcb/breakout/))

![Breakout board](renders/breakout.png)

Most options are **solder jumpers**: small pads next to each other on the board. "Bridged" ones are joined by a thin copper link: to open one, cut that link with a sharp knife and check with a multimeter that it's really open. To close a jumper, put a blob of solder across the pads (remove it with solder wick to open it again). All jumpers come in the state you need to get started, so you only touch them for a specific feature.

1.6 mm, HASL, 31 × 23.6 mm. Wire row: 6 round holes for the wires from the cover (`5V GND SDA SCL INT ID`, no VIN on purpose). Header row: 6-pin header into the breadboard, same order.

> [!IMPORTANT]
> **Two rows, two jobs.**
> - **Wires from the cover:** always into the row of round holes (the phone side). Never onto the header.
> - **5V for the microcontroller and modules:** only from the **header** row (after the diode D1). The 5V in the wire row is the phone's 5 V *before* D1: taking power there skips the protection against USB power flowing back into the phone.
> - **GND, SDA, SCL, INT, ID** are the same signal on both rows; either works.
>
> With only a multimeter attached, both 5V pins read the same (~5.0 V): almost no current flows, so D1 drops almost nothing. The drop (~0.2–0.4 V) shows up once something draws power.

**Through-hole or SMD (v3):** D1, R1 and R2 each have SMD pads between their through-hole pads, wired in parallel. Fit **either** the through-hole part **or** the SMD part, whichever you have: an SMA Schottky diode (e.g. SS14, cathode band toward the header like the through-hole one) and 1206 resistors (0805 should fit too when hand-soldering). The SMD pads only show without the through-hole parts: [renders/breakout-bare.png](renders/breakout-bare.png). v3 is designed but not made yet; the boards I ordered are v2 (through-hole only, [Gerbers](pcb/breakout/dev-toh-breakout-v2-gerbers-ordered.zip)).

| Part | Does | As shipped / fitted | Change it when |
|---|---|---|---|
| **D1** 1N5817 (Schottky), or SS14 (SMA) on the SMD pads | sits in the phone's 5 V line. I *think* it's needed: many small boards (the RP2040-Zero included) tie their 5 V pin directly to USB VBUS, and I couldn't find out whether the phone protects its 5 V output (pin 7) against power coming back in. With D1, USB should be able to stay plugged in while the cover is on the phone (flashing, serial debug). Costs ~0.3–0.45 V, so the breadboard gets ~4.6 V instead of 5 V; fine for the microcontroller, which makes its own 3.3 V | fitted, band (K) toward the header | keep it unless you know pin 7 is protected |
| **R1** 6.2 kΩ (THT or 1206) | ID resistor for **DEV mode** (development ID, no memory chip; the phone should detect the cover without any firmware). **Use while developing** | fitted | |
| **R2** 10 kΩ (THT or 1206) | ID resistor for **CHIP mode** (the microcontroller pretends to be the memory chip; see [ID-modes.md](ID-modes.md)). Needs firmware 0.5+ and two extra wires on the Zero (28 → 26, 29 → 15) | fitted | |
| **JP2** DEV / CHIP (3-pad solder jumper, top right) | connects ID to R1 or R2 | **DEV** (left + middle bridged) | to CHIP: cut the left bridge, check with a multimeter, bridge middle + right with solder. **Never bridge all three** (≈ 3.8 kΩ, not a valid ID: I expect the phone not to recognise it and switch 5 V off) |
| **JP1** INT-GND (solder jumper) | ties INT to GND, so the phone sees the cover as attached | **bridged** | only if the MCU should drive INT itself later (as far as I understand, symbiosis doesn't support cover interrupts yet; its README lists proper interrupt handling as missing). Then cut it and drive INT open-drain (pull low, never high) |
| **JP4** (solder jumper under "5V MEAS") + **J3** (2-pin header) | J3 is a measuring point in the 5 V line; JP4 bridges it so 5 V works without anything on J3 | JP4 **bridged**, J3 empty | to measure what the RP2040 and modules draw (limit 1 A): cut JP4 once, put a multimeter (current range) across J3. **From then on J3 needs a jumper cap or Dupont wire** for normal use, or re-bridge JP4 with solder |
| **JP3** "NO USB" (solder jumper next to D1) | bridges D1, so modules get the full 5 V instead of ~4.6 V (e.g. the RDM630 RFID reader is specified for 4.75–5.25 V) | **open** | bridge only while the microcontroller is **not** on USB (bridged, nothing stops USB power from flowing back into the phone); open it again before plugging USB in |

Header out (`J2`, left to right): `5V` (after D1) · `GND` · `SDA` · `SCL` · `INT` · `ID`.

## ID modes in short

| | DEV | CHIP |
|---|---|---|
| ID resistor (JP2) | 6.2 kΩ | 10 kΩ |
| Phone sees | vendor/product `0000/0000`, no name | what the RP2040's emulated memory chip says: `0002/0001`, "TOH DevKit", vendor name, websites |
| Firmware needed for detection | no | **yes** (firmware 0.5+ answers at 0x50 within 100 ms; its image says "leave power on", so 5 V stays on) |
| Use for | developing, flashing, anything unstable | the real-product path, the "install the companion app" link |

The firmware always serves both 0x50 and its own address 0x42, so switching modes is only the jumper (plus the two CHIP-mode wires, which do no harm in DEV mode). **Building your own cover on the DevKit?** Give it its own identity: set vendor 0x0000 (or your own vendor ID) and your own product ID in `scripts/make_toh_image.py` and rebuild, so the phone doesn't apply the TOH DevKit's config to it. Details, checks and failure symptoms: **[ID-modes.md](ID-modes.md)**.

## Parts

- Printed: [model/breadboard-default-bump/ctohm-dev.stl](model/breadboard-default-bump/ctohm-dev.stl) (frame) + [model/breadboard-default-bump/ctohm-bump-roof-down.stl](model/breadboard-default-bump/ctohm-bump-roof-down.stl) (camera bump)
- Contact board: order with 0.6 mm, ENIG, vias tented (Gerbers: [pcb/contact/dev-toh-contact-gerbers.zip](pcb/contact/dev-toh-contact-gerbers.zip))
- Breakout board: order with defaults, 1.6 mm, HASL ([pcb/breakout/dev-toh-breakout-gerbers.zip](pcb/breakout/dev-toh-breakout-gerbers.zip))
- For the breakout: 1N5817 (or SS14, SMA), 6.2 kΩ and 10 kΩ (1/4 W THT, or 1206/0805 SMD), 1×6 and 1×2 male header, jumper cap or female–female Dupont wire (only after cutting JP4)
- 6 thin wires (28 AWG silicone works), 170-hole mini breadboard (self-adhesive, fits on the back), RP2040-Zero, CA glue or thin double-sided tape for the contact board, multimeter

## Printing

- **Frame:** load as exported, outside face down. cTOH-M's authors recommend ASA with X/Y scaled to 100.3 % (needs an enclosed printer); PETG should work without. PLA is not advised (softens from the phone's heat, creeps under the clip tension). Check the side hooks for overhangs in the slicer
- **Bump:** [model/breadboard-default-bump/ctohm-bump-roof-down.stl](model/breadboard-default-bump/ctohm-bump-roof-down.stl), roof (outer face) down, without supports: the visible side gets the bed's surface like the frame, the walls grow straight up, and only the ~1 mm lip at the open edge overhangs slightly. The older [model/breadboard-default-bump/ctohm-bump.stl](model/breadboard-default-bump/ctohm-bump.stl) (open side down, roof on the source's built-in supports) printed poorly for me
- The indent floor sits at 0.8 mm and the inner surface at 1.4 mm, both multiples of 0.2 mm, so 0.2 mm layers give the 0.6 mm pocket depth exactly
- **After printing check:** the cover clips on firmly, the bump fits its opening, the indent is clean (no support remains) and ~0.6 mm deep. If the board is tight in the indent, sand its edge lightly

## Assembly

1. **Contact board** into the indent, gold pads toward the phone, square pad 1 next to the slot side. Glue it at the edges. It must sit flush; if pins don't make contact later, shim it from behind (a layer of tape)
2. **Breakout:** D1 (band toward the header), R1 6.2 kΩ, R2 10 kΩ (through-hole or SMD, one per position), 6-pin header (pins down). Leave the jumpers as shipped (DEV, INT-GND bridged, JP4 bridged, NO USB open)
3. **Wires:** six wires (not VIN) from the contact board's wire pads (wiring diagram: [renders/wiring.png](renders/wiring.png); pads alone, seen from outside: [renders/wire-pads-outside.png](renders/wire-pads-outside.png)), out through the slot, into the breakout's **wire row** (round holes) by label, never onto the header. Keep them short and flat; stick the breadboard on the outside of the cover near the slot
4. **RP2040-Zero** on the breadboard: **header** `5V` → Zero `5V` (never the wire row's 5V, see the box under Breakout board), `GND` → `GND`, `SDA` → GP26, `SCL` → GP15 (any I²C pair works if the firmware matches; see [firmware/README.md](firmware/README.md)); for CHIP mode also **GP28 → GP26** and **GP29 → GP15** (the RP2040's second I²C block, which answers as the memory chip), optionally `INT`/`ID` to spare pins for monitoring only. No I²C pull-ups. 3.3 V modules: the Zero's 3V3 is weak, give radios their own 3.3 V regulator from `5V`

## First test (no firmware needed)

Once it's built: cover on the phone, then over SSH (developer mode, no root):

```
cat /sys/class/yft_pogo_pin/*adc_value      # DEV: 600–799, CHIP: 800–999, nothing attached: ~1820
cat /sys/class/yft_pogo_pin/*int_state      # 0 = attached
cat /sys/class/yft_pogo_pin/*5v_out_state   # 1 = 5 V on (must stay 1)
gdbus call --system --dest org.sailfishos.tohd1 --object-path /org/sailfishos/tohd1 \
  --method org.freedesktop.DBus.ObjectManager.GetManagedObjects   # DEV: VendorId 0, ProductId 0
```

Then you should measure ~4.6 V between the header's `5V` and `GND`.

**Result on the first unit (2026-11-19, DEV mode):** `adc_value` 757, `int_state` 0, `5v_out_state` 1, D-Bus VendorId 0 / ProductId 0 with `LeavePowerOn` true. Voltage: 5.03 V at the header with nothing connected (D1 drops almost nothing without current), **4.79 V at the RP2040-Zero's 5V pin** once the Zero is connected (D1's drop shows under load). Before putting it on the phone, I checked with a multimeter (cover off, on the gold pads) that there's no short between 5V, GND, VIN and the I²C lines, and that INT–GND is closed.

## If something goes wrong: check first

- **Contact trouble** (not detected, flaky I²C, wrong ADC value) or the cover lifting/rattling at the bottom: the cTOH-M frame holds only with 12 hooks on the two long sides, while Jolla's covers have two more clips right next to the contact pads (`renders/clips-compare.png`). The 7 springs may push the plate away from the pins. Test: press the cover down over the pads; if it then works, that's it. Quick fix: shim the contact board. Real fix: add those two clips or a stiffening rib in `scripts/make_dev_cover.py`

  ![Clips: Jolla's cover vs cTOH-M](renders/clips-compare.png)

- **Breadboard gets no 5 V:** JP4 was cut for measuring and J3 has no jumper (or re-bridge JP4). Also check the cover is detected (`5v_out_state` = 1)
- **ADC reads ~400–600 / 5 V switches off right away:** all three JP2 pads bridged
- **CHIP mode doesn't work:** [ID-modes.md](ID-modes.md) → "If CHIP mode doesn't work". First go back to DEV to separate firmware problems from contact problems

## Firmware ([firmware/](firmware/))

RP2040-Zero as I²C target at **0x42** (register map in [firmware/devkit-fw/devkit-fw.ino](firmware/devkit-fw/devkit-fw.ino)): magic `TOHD`, version, uptime, the Zero's RGB LED, an LED on GP14, and (v0.5) bench registers for a bus speed test. Build and flash: [firmware/README.md](firmware/README.md).

**Lesson learned: the TOH bus doesn't support clock stretching.** With a logic analyzer I saw the phone keep clocking while the RP2040 held SCL low, so reads came back bit-shifted. That's expected on an I3C bus (old-style I²C devices must not stretch the clock there). The Arduino Wire library's interrupt handler needed ~9 µs to answer a read, which is far too slow, so the firmware lets core 1 poll the I²C block instead. Any microcontroller on a TOH has to have its answer ready at once.

## Phone side ([phone/](phone/))

One RPM (`phone/build-rpm.sh`; Go binaries cross-compiled, the app is plain QML):

- **`toh-i2c`**: command-line tool for one I²C transfer without root, e.g. `toh-i2c 0x42 w 0x00 r 6` → `54 4f 48 44 00 03` ("TOHD", version 0.3). `toh-i2c hold 30` keeps the bus powered for 30 s (handy for measuring SDA/SCL). `toh-i2c bench` measures the bus speed against firmware 0.5+: about **44 kB/s** in both directions with transfers of 1 KB or more, 0 errors (the phone runs the bus at a fixed 400 kHz; small transfers are slower, ~27 kB/s at 16 bytes)
- **`toh-devkitd`**: small service on the session D-Bus (`io.github.lorenz_graf.TohDevkit`), started on demand; the app talks to it
- **TOH DevKit app**: switch + brightness for the GP14 LED, colour field + brightness for the RGB LED
- **symbiosis config** for DEV mode (`/usr/share/tohd-1/tohs/0000/0000/devkit.yaml`): allows those two programs on the bus and lists 0x42 and 0x50 (every address used must be listed)

How it works: symbiosis lends the TOH bus over D-Bus (`org.sailfishos.tohd1`, `BorrowI2cDevAccess`) to programs whose path is listed in the cover's config. It reads the config when the cover is attached, so after installing, take the cover off and put it back on. Details: [phone/README.md](phone/README.md).

As far as I found, Sailfish has no way to prompt for a companion app on attach; in CHIP mode the product link at least ends up on D-Bus (`ProductWebsite`) for a helper to show.

## Next steps

- ~~Print, assemble, first test~~ done (DEV mode detected)
- ~~RP2040 firmware + phone package, LEDs from an app~~ done
- Firmware: garbage on the first read after a restart (the lock-up holding SCL low is fixed in v0.4)
- RPM: restart a running `toh-devkitd` on update (symbiosis refuses a process whose program file was replaced)
- ~~CHIP mode: the memory-chip image at 0x50~~ done (firmware 0.5)
- Modules: IR first, then CC1101 (433 MHz), RDM630 (125 kHz RFID; 5 V UART, needs a divider to 3.3 V), SX1262 LoRa (own 3.3 V regulator)

## Design notes (why it is like this)

- **No pogo pins, no screw:** the phone has the springs; Jolla's own covers use a small flat pad board held by the cover. Here it sits in the cTOH-M frame's indent
- **Positions:** taken from Jolla's cover model and the pin positions in the official back drawing, then checked by hand with a cheap caliper against my phone and my Inari Blue cover: pin tips ~0.9 mm, sticking out ~0.5 mm; the Inari's pads ~2.3 mm at 2.90 mm pitch, flush with its inner surface. Measured from the two clips next to the connector, the model and my Inari seemed to agree within ~0.15 mm (`renders/measure-cover-pads.png`). Honestly, I YOLO'd it: these are my own measurements and might be off; the first print and the real boards will show

  ![Measurements on a real Inari Blue cover](renders/measure-cover-pads.png)

- **0.6 mm board in a 0.6 mm indent** should give flush pads, as I measured on my Inari; the springs should then see about the same height as with Jolla's covers
- **Wires out the back through a slot** under the board's arm, so the solder blobs sit in the slot instead of lifting the board
- **Polling instead of INT:** as far as I understand, symbiosis only uses INT for attach/detach today
- **1N5817 kept** even though it costs ~0.4 V: I couldn't find out whether the phone protects pin 7, and the RP2040-Zero has no diode of its own. If someone knows pin 7 is protected, it could go

### Coordinates used in the scripts

`u` = mm from the phone's right edge, `v` = mm from its bottom edge, seen from behind. Pins: 1 (19.8, 8.45), 2 (19.8, 5.55), 3 (16.9, 8.45), 4 (16.9, 5.55), 5 (14.0, 8.45), 6 (14.0, 5.55), 7 (11.1, 8.45). Model frame (`model/`): X = −37 + u, Y = −78.8 + v, inside of the cover = +Z. KiCad top view = seen from behind the phone: X = 100 − u, Y = 100 − v.

## Files

- `model/breadboard-default-bump/`: the DevKit cover as built, for a breadboard on the back: the wires go out through a slot in the cover. `ctohm-dev.stl`: cover frame (outside face down, ready for the slicer). `ctohm-bump-roof-down.stl`: camera bump (print roof down; `ctohm-bump.stl` is the older open-side-down variant). `indent-outline.txt`: indent outline used for the PCB
- `model/enclosed-wide-bump/` (not printed yet): a generic base for enclosed covers, with no breadboard and no wires outside: the electronics sit in a compartment in a wider camera bump, and the wires run inside the cover. The wider bump should also stop the phone from rocking when it lies on its back (the stock bump is off-centre). `ctohm-cover.stl`: the cleaned-up cTOH-M frame (as above) with a wide cutout and a 6.5 mm cable channel from the contact board up to it. `ctohm-bump.stl`: the bump, 5.7 mm from both long edges, with a compartment on the phone side for electronics. A ledge around the bump sits in a rebate in the cover, flush with the cover's inside, so the phone should press it flat; small snap beads should hold the bump in the cover when it's off the phone. The middle of the top edge has no ledge, to leave room for parts that look out of the phone's top edge (`renders/wide-bump-joint.png`). `ctohm-lid.stl`: snaps in to close the compartment. Made by `scripts/make_wide_bump.py`
- STEP files of all models are in a `step/` folder next to the STLs
- [pcb/contact/](pcb/contact/), [pcb/breakout/](pcb/breakout/): `make_board.py` generates the KiCad board (edit the script, not the board), `README.md` with details, `dev-toh-*-gerbers.zip` = current design (breakout: v3; the ordered v2 is `dev-toh-breakout-v2-gerbers-ordered.zip`)
- [ID-modes.md](ID-modes.md): DEV vs CHIP mode in detail
- `renders/`: `dev-cover.png` (model + slot), `pcb-check.png` (contact board in the cover), `breakout.png` (with through-hole parts), `breakout-bare.png` (bare board, shows the SMD pads), `clips-compare.png` (Jolla's clips vs cTOH-M's), `measure-cover-pads.png` (measurements on a real Inari Blue), `wiring.png` (cover slot → breakout), `wire-pads-outside.png` (wire pads seen through the slot)
- `scripts/`: FreeCAD/Blender/Python scripts for the models and images. `ctohm_base.py` is the cleaned-up cTOH-M frame and `wide_bump.py` the wide bump's shape (cutout + closed bump); every cover script starts from them, also in other projects, so a fix to the frame is made once
- [firmware/](firmware/): RP2040-Zero firmware (Arduino)
- [phone/](phone/): phone package (CLI tool, D-Bus service, app, symbiosis config, RPM build)
- `media/`: photos and screenshots of the first build

## Rebuilding

Tools: FreeCAD (`freecadcmd`), Blender, KiCad 10 (`kicad-cli`, Python `pcbnew`), Python 3 with Pillow.

- **Models:** clone [sailfishos/toh-designs](https://github.com/sailfishos/toh-designs), then from `scripts/`: `TOH_DESIGNS=/path/to/toh-designs freecadcmd -c "exec(open('make_dev_cover.py').read())"` (and `make_bump.py`)
- **Contact board:** needs the footprint `Jolla_JP2601_TOH_Contact_7P_P2.90mm_Pads` (`JOLLATOH_LIB=/path/to/JollaTOH.pretty python3 make_board.py`); the generated `.kicad_pcb` already embeds it, so opening and ordering need nothing extra. **Breakout:** `python3 make_board.py` (KiCad standard libraries only)
- **Check and export:** `kicad-cli pcb drc --severity-all -o drc.rpt <board>.kicad_pcb` (0 errors), then the Gerber/drill commands in each board's README
- **Images:** usage line at the top of each script

## License and credits

BSD-3-Clause, see [LICENSE](LICENSE): use, modify and redistribute freely (also commercially), keep the copyright notice, and don't use the authors' names to promote derived products.

- `model/` files are derived from Jolla's [toh-designs](https://github.com/sailfishos/toh-designs) (the cTOH-M community frame and camera bump, and measurements from `jolla/toh-3d-model.step`), © 2026 Jolla Mobile Ltd, also BSD-3-Clause. Thanks to the cTOH-M authors. Not affiliated with or endorsed by Jolla
- Everything else (PCBs, scripts, docs, renders): © 2026 Lorenz Graf and contributors

Contributions (pull requests) are accepted under the same BSD-3-Clause license.
