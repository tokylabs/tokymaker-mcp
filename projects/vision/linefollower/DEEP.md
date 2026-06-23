# linefollower — Deep Dive

## 1. Overview
Five implementations that cover the IR-vs-Pixy and DC-vs-servo cross product of Tokymaker line followers. All five share the same proportional differential-drive control law; what changes is the error-sensor and the output block. The family is the platform's clearest demonstration that perception and actuation are independent design choices around a stable control core.

## 2. Vision model
### IR variants (`linefollower_kp_dc_motors.xml`, `linefollower_ir_kp_servo_motors.xml`)
- No camera; head port is free.
- Four analog inputs read into `light1..light4` via `read_input`.
- Threshold logic in the file uses `LT 5` (sensor sees line / black) and `EQ 100` (saturated white) chained with `AND`/`OR` (`logic_operation`) to map the 4-bit sensor pattern to an integer `error` (values 3, 2, 1, 0, −1, −2, −3 etc., chosen so a weighted-sum interpretation maps line position to a signed deviation).

### Pixy variants (`linefollower.xml`, `linefollower__camera.xml`, `porche_intersection_signs_selfdriving.xml`)
- `pixy_init(addrLast=4, mode=1)` → line firmware mode.
- Each tick: `pixy_updatelinemainfeatures` → `pixy_islinevector` guard → read endpoint attrs 10/11/12/13 (and attr 0 = index) via `pixy_getlinevectorattr`.
- Intersection / barcode events: `pixy_getlinebarcode` compared against integer codes; matched codes call `pixy_setnextturn(±90)` so the Pixy itself chooses the path through the next intersection.
- Steering bias `pixy_setdefaultturn(0)` keeps the robot going straight at unannounced intersections.

## 3. Control architecture
A single proportional differential mix, with the same variable names across files:
```
error = (sensor) - center
leftWheel  = speed - kp * error
rightWheel = speed + kp * error
```
- IR `error`: signed integer derived from the 4-IR threshold ladder.
- Pixy `error`: `((x0 + x1) / 2) - frame_center_x`, i.e. the line vector's midpoint x relative to the camera center.
- `Ki`, `Kd` variables exist in the camera files but the active math sums only Kp*error in the motor expressions; the I/D terms are scaffolded for tuning but not wired into the final mix.
- Output mapping: `outservo` for continuous-rotation servos (90 = stop, >90 forward, <90 reverse); `output` + `outputState` for DC motors via dotDrv (OUT≥60 routes to the motor shield, with sign and PWM split).

## 4. Block-by-block walkthrough (linefollower.xml — Pixy + servo)
1. `pixy_init(addrLast=4, mode=1)` and `pixy_setdefaultturn(0)`; `pixy_setlamp` on.
2. `main_repeat`:
   - `pixy_updatelinemainfeatures`.
   - `controls_if pixy_islinevector`:
     - read endpoints into local vars from `pixy_getlinevectorattr(attr)`.
     - compute `error = midpoint(x0,x1) - center`.
     - `leftWheel = speed - Kp*error`, `rightWheel = speed + Kp*error`.
     - `outservo(L, leftWheel)`, `outservo(R, rightWheel)`.
   - `controls_if pixy_getlinebarcode == 6`: `pixy_setnextturn(-90)` (right at next intersection).
   - `controls_if pixy_getlinebarcode == 5`: `pixy_setnextturn(90)` (left at next intersection).
   - `pixy_setled` for camera-side state; OLED for app-side debug.
3. Procedures (`procedures_defnoreturn`) wrap motor write to keep the loop body short.

## 5. Hardware wiring
- IR files: head port free; 4 analog inputs to IR array; DC motors via dotDrv on OUT≥60 or continuous servos on OUT<60.
- Pixy files: head port owned by Pixy (`setHeadPort(1)`); sonar excluded. Camera variants use OLED (`screen_*`) for debug; `linefollower__camera.xml` uses `GamepadSliderInput` to expose `speed` for runtime tuning.
- `setserialrgb` on NeoPixel for status.

## 6. Patterns demonstrated
- Identical proportional differential-drive across modalities.
- Sensor-agnostic error: IR threshold-encoded vs Pixy line-vector midpoint, both yielding a signed `error`.
- Pixy as both perception and intersection-routing co-processor (`pixy_setnextturn` from barcode).
- Gamepad-driven speed override at runtime (in `linefollower__camera.xml`) — non-blocking parameter tuning.
- Procedure extraction (`procedures_defnoreturn`) to keep the loop legible.

## 7. Gotchas
- Head-port mutex: Pixy files cannot also `ultrasonic_read`. IR files keep the head port free.
- `pixy_updatelinemainfeatures` must run before any line query in the same tick.
- `outservo` on continuous-rotation servos centers at 90; the `speed ± Kp*error` formula assumes `speed` is biased toward 90.
- Pixy line mode requires the line-tracking firmware loaded on the camera (separate from CCC).
- IR threshold constants (5, 100) in the file are paper-white / black-tape calibrated — different surfaces need re-tuning.
- The Ki/Kd variables in camera files are declared but unused in the motor expression — don't be misled by their presence.

## 8. MCP authoring guidance
- Swap IR ↔ Pixy: replace the `error` expression only; leave the motor mix alone.
- Swap DC ↔ servo: replace the output block (`output`/`outputState` ↔ `outservo`); leave perception alone.
- Add full PID: extend the motor expression to `Kp*err + Ki*sum_err + Kd*rate_err` — the variables already exist in the camera files.
- Add intersection logic: map more `pixy_getlinebarcode` values to `pixy_setnextturn` angles. Use `pixy_islineintersection` to count crossings.

## 9. Variants table
| File | Sensor | Motors | Extras | Kp wired | Notes |
|---|---|---|---|---|---|
| `linefollower_kp_dc_motors.xml` | IR×4 | DC (dotDrv) | Touch start/stop | Yes (`kp`) | IR threshold ladder |
| `linefollower_ir_kp_servo_motors.xml` | IR×4 | Continuous servo | Touch start/stop | Yes | Same logic as DC, servo output |
| `linefollower.xml` | Pixy line | Servo | OLED debug | Yes (`Kp`) | Adds barcode → nextturn |
| `linefollower__camera.xml` | Pixy line | Servo | Gamepad speed slider | Yes | Live-tunable `speed` |
| `porche_intersection_signs_selfdriving.xml` | Pixy line | Mixed | Intersection routing | Yes | Parent of `self-driving-porche` (same MD5) |

## 10. Representative XML snippet
```xml
<block type="pixy_init"><field name="addrLast">4</field><field name="mode">1</field>
<block type="main_repeat">
  <block type="pixy_updatelinemainfeatures">
  <block type="controls_if">
    <block type="pixy_islinevector">
    <block type="variables_set"><field name="VAR">error</field>
      <block type="math_arithmetic"><field name="OP">MINUS</field>
        <block type="math_arithmetic"><field name="OP">DIVIDE">
          <block type="math_arithmetic"><field name="OP">ADD</field>
            <block type="pixy_getlinevectorattr"><field name="attr">10</field>
            <block type="pixy_getlinevectorattr"><field name="attr">12</field>
```
