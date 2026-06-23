# camera-cccc — Deep Dive

## 1. Overview
Leo's `camerCCC_4.3.xml` is the minimal, didactic Pixy2 CCC reader for Tokymaker. It exercises every block needed to bring up the camera in Color Connected Components mode, detect blocks of a single trained color signature, and surface every numeric attribute the firmware exposes through `pixyGetBlockAttr`. There is no actuator — the family's job is to teach the read pipeline.

## 2. Vision model
- Mode: `pixy_init` with `mode=0` → CCC. The code generator emits `setHeadPort(1); pixyStart(0x54, 0)` in `setup_post`.
- Address: `addrLast=4` → I2C 0x50 + 4 = 0x54 (default Tokymaker Pixy address).
- Signatures: only signature 1 is checked. `pixy_ishasblockkind` is fed five octal digits N5..N1 = 0,0,0,0,1, which the firmware packs into the integer 1 and passes to `pixyIsHasBlockKind`.
- Cadence: one `pixy_updateblocks` per `main_repeat` tick, followed by all reads on block index 1 (the largest by area, per Pixy2 convention).
- Attrs read: 0 (signature), 1 (angle), 2 (id), 10 (x), 11 (y), 12 (width), 13 (height). Attrs < 10 are cast to int16 per the dictionary.

## 3. Control architecture
None. The program is purely a sensor exposition. The "control output" is informational: OLED text fields plus the Pixy's onboard RGB LED, driven green when sig-1 is present and red otherwise.

## 4. Block-by-block walkthrough
1. `pixy_init(addrLast=4, mode=0)` — registers `setHeadPort(1)` and `pixyStart(0x54, 0)` for `setup()`.
2. `pixy_setlamp(upper=0, lower=0)` — both lamps off (well-lit demo).
3. `main_repeat`:
   - `pixy_updateblocks` — refresh the frame buffer (mandatory before any `pixy_getblockattr` or `pixy_ishasblockkind`).
   - `controls_if pixy_ishasblockkind(0,0,0,0,1)`:
     - read x/y/w/h/sig/id/angle into temporaries via `pixy_getblockattr(1, attr)`
     - emit OLED fields with `screen_setcursor` + `print_screen`
     - call `pixy_setled(0,255,0)` and a NeoPixel status via `setserialrgb`
   - else branch: `pixy_setled(255,0,0)`, blank fields
   - `update_screen` once per tick (single OLED flush)
   - `delayms` pacing

## 5. Hardware wiring
- Head port: Pixy2 (I2C, 0x54). `setHeadPort(1)` is implicit through `pixy_init` — this family cannot coexist with `ultrasonic_read`.
- OUT pins: none driven.
- OLED: 0x3D, started by the generator's `setups_post`.
- NeoPixel: one onboard RGB used for app-side status separate from the Pixy LED.

## 6. Patterns demonstrated
- The canonical "init once, update each tick, then read attrs" cadence.
- Octal-packed signature filter via `pixy_ishasblockkind`.
- Full attr-code coverage (0,1,2,10–13) — useful as a reference card.
- Dual status indicators (Pixy LED + NeoPixel) to debug whether the issue is camera-side or program-side.

## 7. Gotchas
- Head-port mutex: any `ultrasonic_read` in the same program will conflict — `pixy_init` forces `setHeadPort(1)`, sonar wants `setHeadPort(0)`.
- `pixy_getblockattr` is undefined behavior without a same-tick `pixy_updateblocks`.
- The block index is 1-based; index 1 is always the largest detected block.
- Signature 1 must be physically trained on the Pixy2 (button-press procedure) before the demo will detect anything — Tokymaker cannot train signatures in software.
- Low-light scenes need `pixy_setlamp(1,1)` or `pixy_setcamerabrightness(>50)`.

## 8. MCP authoring guidance
- To detect a different color: re-train sig 1 on the Pixy, no code change. To detect multiple sigs: change `pixy_ishasblockkind` digits (e.g. N1=1, N2=1 → also accept sig 2), or read `pixy_getblockattr(i, 0)` and branch.
- To drive motors from this template: add an error-from-center calculation, `error = x - 160` (Pixy2 frame is 316×208; center x ≈ 158–160), then map `error * Kp` to `outservo`/`output`.
- To swap the chassis: keep the perception half intact; only the motor blocks change.

## 9. Variants table
Single file. No experimental trajectory in this family — see `chasing-ball` for the actuator-augmented evolution.

## 10. Representative XML snippet
```xml
<block type="pixy_init"><field name="addrLast">4</field><field name="mode">0</field>...
<block type="pixy_setlamp"><field name="upState">0</field><field name="lowState">0</field>...
<block type="main_repeat">
  <block type="pixy_updateblocks">
  <block type="controls_if">
    <block type="pixy_ishasblockkind">
      <field name="N5">0</field><field name="N4">0</field><field name="N3">0</field>
      <field name="N2">0</field><field name="N1">1</field>
    <block type="pixy_getblockattr"><field name="attr">10</field><value name="index">1</value>
    ...
```
