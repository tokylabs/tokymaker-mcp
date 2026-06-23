# self-driving-porche — Deep Dive

## 1. Overview
A Pixy2 line-following car with self-driving extensions: it reads on-track barcodes as "signs" and feeds the result back into the Pixy's own intersection-routing hint API. The same XML file appears in the `linefollower` family — there it is one of five sensor/motor variants, here it is the standalone "self-driving" demo for showing intersection logic in isolation.

## 2. Vision model
- Mode: `pixy_init(addrLast=4, mode=1)` → line firmware, I2C 0x54, `setHeadPort(1)`.
- Cadence: one `pixy_updatelinemainfeatures` per `main_repeat` tick; `pixy_islinevector` gates all subsequent line reads.
- Vector attrs used: 0 (index), 10, 11, 12, 13 (endpoint coordinates) via `pixy_getlinevectorattr`.
- Barcodes: `pixy_getlinebarcode(1)` returns the integer 0..15 detected on the current line, compared by `logic_compare EQ` against literals to trigger steering hints.
- Steering hints: `pixy_setdefaultturn(0)` (go straight when no hint is given) and `pixy_setnextturn(±90)` (override for the next intersection). The Pixy firmware itself executes the hint by selecting which exit vector to follow.

## 3. Control architecture
- Error: `error = ((x0 + x1) / 2) - frame_center_x`, midpoint of the line vector relative to the camera's optical center.
- Law: P-only in practice. Variables `Kp`, `Ki`, `Kd` are present but only `Kp*error` is wired into the motor mix; I and D scaffolding is left in for tuning experiments.
- Mix: `leftWheel = speed - Kp*error`, `rightWheel = speed + Kp*error`. `speed` is the open-loop forward bias (overridable by `GamepadSliderInput`).
- Output: `outservo` on continuous-rotation wheels (90 = stop, biased ±) plus `output`/`outputState` for any DC channel via dotDrv.
- Intersection control is delegated to the Pixy: by writing a hint (`pixy_setnextturn`) when a barcode is recognised, the camera selects the correct outgoing vector at the next intersection without imperative branching in the Tokymaker code.

## 4. Block-by-block walkthrough
1. `pixy_init(addrLast=4, mode=1)`, `pixy_setlamp(upper=1)`, `pixy_setdefaultturn(0)`, optional `pixy_setnextturn(90)` for the first intersection.
2. Optional `GamepadSliderInput` → `speed` (live tuning).
3. `main_repeat`:
   - `pixy_updatelinemainfeatures`.
   - `if pixy_islinevector`: read endpoint attrs, compute `error`, run mix, drive `outservo` and `output`/`outputState`.
   - `if pixy_getlinebarcode == 5`: `pixy_setnextturn(90)` — turn left at next intersection.
   - `if pixy_getlinebarcode == 6`: `pixy_setnextturn(-90)` — turn right at next intersection.
   - `pixy_setled` for camera-side debug; OLED `screen_drawline` to render the detected line vector.
4. Helper `procedures_defnoreturn` for the motor write call.

## 5. Hardware wiring
- Head port: Pixy (`setHeadPort(1)`) — mutually exclusive with `ultrasonic_read`.
- OUT pins: ≥60 dispatched through the dotDrv motor shield; <60 native servos.
- OLED 0x3D for debug; NeoPixel for app-side status (`setserialrgb`).

## 6. Patterns demonstrated
- Pixy-as-coprocessor: intersection path selection lives in camera firmware, not in Blockly. The user code only labels which exit to prefer (`pixy_setnextturn`).
- Barcode → action lookup using `logic_compare EQ` chains.
- Live speed override via gamepad without restarting the program.
- OLED debug: drawing the live line vector exposes whether perception or control is at fault during tuning.

## 7. Gotchas
- Head-port mutex with sonar applies.
- Barcodes must be physically present on the track at the right location — they need a window in the camera's field of view *before* the intersection so the hint is set in time.
- `pixy_setnextturn` is consumed at the next intersection; setting it more than once before an intersection overwrites previous hints.
- The barcode integer space is 0..15; the file only handles 5 and 6 — other codes are ignored.
- The same XML is referenced by two families: edits here should be considered against the `linefollower` family's expectations.

## 8. MCP authoring guidance
- More signs: add more `EQ` branches mapping additional barcode codes to `pixy_setnextturn` angles (0 for straight, ±90, or other supported angles).
- Convert to PID: wire `Ki*sum_error` and `Kd*rate_error` into the motor mix; the variables are already declared.
- Add stop signs: reserve a barcode that, when seen, sets `speed = 0` for a delay before resuming.
- Reuse without intersections: drop the barcode branches and the file becomes a clean Pixy P-line-follower.

## 9. Variants table
Single file (intentional duplicate with `linefollower/`). See `linefollower/DEEP.md` for the broader IR/Pixy × DC/servo modality matrix this XML caps.

## 10. Representative XML snippet
```xml
<block type="pixy_init"><field name="addrLast">4</field><field name="mode">1</field>
<block type="pixy_setdefaultturn"><field name="angle">0</field>
<block type="main_repeat">
  <block type="pixy_updatelinemainfeatures">
  <block type="controls_if">
    <block type="pixy_islinevector">
    <block type="variables_set"><field name="VAR">error</field>
      <!-- midpoint(x0,x1) - center -->
  <block type="controls_if">
    <block type="logic_compare"><field name="OP">EQ</field>
      <block type="pixy_getlinebarcode">
      <block type="math_number"><field name="NUM">6</field>
    <block type="pixy_setnextturn"><field name="angle">-90</field>
```
