# chasing-ball — Deep Dive

## 1. Overview
A five-file evolution of a Pixy2-guided ball-chaser. The perception half stays nearly constant — read the largest signature-1 block per frame — while the control half is iterated from a single-Kp pan loop into a full multi-axis PID with pan, tilt, translate, and rotate gains. The family is the canonical Tokymaker demonstration of "one perception template, many control laws."

## 2. Vision model
- Mode: CCC. `pixy_init(addrLast=4, mode=0)` → `setHeadPort(1); pixyStart(0x54, 0)`.
- Signature filter: `pixy_ishasblockkind(N5..N1 = 0,0,0,0,1)` — sig 1 only.
- Per-tick: `pixy_updateblocks` then `pixy_getblockattr(index=1, attr)`:
  - attr 10 → `Pixy_X` (column 0..316)
  - attr 11 → `Pixy_Y` (row 0..208)
  - attr 12 → block width (proxy for distance in `chasing_2`)
- Lamp & exposure: `pixy_setlamp` and `pixy_setcamerabrightness(Pixy_Brightness)` — brightness is a runtime variable, suggesting interactive tuning.

## 3. Control architecture
Across files the structure is:
```
error_x = Pixy_X - frame_center_x
error_y = Pixy_Y - frame_center_y
sum_error_x  += error_x         // I
rate_error_x  = error_x - Pixy_X_prev    // D (on measurement)
control_x     = Kp*error_x + Ki*sum_error_x + Kd*rate_error_x
Pixy_X_prev   = error_x
```
Variants:
- `chasing-ball.xml` (Ben) and `chasing_3.xml`: single scalar Kp / Ki / Kd.
- `chasing1.xml`: scalar PID, with explicit `pixy_ishasblockkind` guard and `pwm`, `rotation_error`, `sum_rotation_error` for rotational outer loop.
- `chasing_2.xml`: per-axis PID — `Kp_pan`, `Kp_tilt`, `Kp_translate`, `Kp_rotate`, each with matching Ki/Kd. Uses `math_map` to project errors onto servo/motor ranges.
- `follow-the-ball_1.xml`: scalar PID, earliest, fewer guards.

Actuator mapping: `outservo` for pan/tilt gimbal; differential `output` / `outputState` for two-wheel chassis (`logic_hl` to set direction pins).

## 4. Block-by-block walkthrough (chasing_2.xml — most complete)
1. Init: `pixy_init`, `pixy_setlamp(0,0)`, `pixy_setcamerabrightness(Pixy_Brightness)`, `dotdrv_init`.
2. `main_repeat`:
   a. `pixy_updateblocks`.
   b. `if pixy_ishasblockkind(0,0,0,0,1)`:
      - `Pixy_X = pixy_getblockattr(1, 10)`, `Pixy_Y = pixy_getblockattr(1, 11)`.
      - `error x = Pixy_X - center_x`, `error y = Pixy_Y - center_y`.
      - Update integrators (`math_change sum_error_x`) and derivatives (`rate_error_x = error_x - Pixy_X_prev`).
      - Compute `Pan = Kp_pan*err + Ki_pan*sum + Kd_pan*rate`, similarly `Tilt`, `translation`, `rotation`.
      - `math_map` projects PID outputs to actuator ranges.
      - `outservo(pan, Pan)`, `outservo(tilt, Tilt)`.
      - Differential motor mix: `output(left, translation - rotation)`, `output(right, translation + rotation)` with `outputState`/`logic_hl` setting direction.
      - Store `Pixy_X_prev`, `Pixy_Y_prev`, `Error_Prev`.
   c. else: hold/stop, blink LED.
   d. `istouchclicked` toggles run/pause.

## 5. Hardware wiring
- Head port: Pixy (`setHeadPort(1)`). Sonar excluded.
- OUT pins ≥ 60 → dotDrv (motor shield) DC motors; OUT < 60 → native servo via `outservo`.
- Two servos (pan, tilt) on the gimbal.
- Touch pad start/stop.

## 6. Patterns demonstrated
- Error-from-center recipe (`Pixy_X - center`).
- Three error histories (proportional, integral via `math_change`, derivative via "prev - current").
- Scalar → multi-axis PID refactor (chasing-ball → chasing_2).
- `math_map` to convert PID float outputs into servo/motor integer ranges.
- Runtime brightness tuning via a variable, not a constant.
- Single-signature guard with `pixy_ishasblockkind` before any `pixy_getblockattr` to avoid stale reads when target leaves frame.

## 7. Gotchas
- Head-port mutex with sonar.
- `pixy_getblockattr` returns garbage without a same-tick `pixy_updateblocks`.
- Integral wind-up: none of the files clamp `sum_error_x` — extended target loss can saturate the integrator.
- Derivative is computed on measurement (not error), which is robust but means a Kd retune is needed if frame_center shifts.
- Width-as-distance (attr 12) is monotonic only when the camera and ball orientation are roughly stable.

## 8. MCP authoring guidance
- New target color → re-train sig 1 on the Pixy; no code change.
- New chassis → swap motor mix; perception/PID untouched.
- Convert to bang-bang for teaching: replace the PID line with `if error_x > 0 then turn right else turn left`.
- Convert to pure pan-tilt tracker → drop the differential motor mix, keep `outservo` for pan/tilt only.

## 9. Variants table
| File | Control law | Per-axis gains? | Notes |
|---|---|---|---|
| `follow-the-ball_1.xml` | Scalar PID + `math_map` | No | Earliest |
| `chasing-ball.xml` (Ben) | Scalar PID | No | Single Kp/Ki/Kd |
| `chasing1.xml` | Scalar PID + rotation outer | No | Adds `pwm`, `rotation_error` |
| `chasing_3.xml` | Scalar PID | No | Slimmed version of chasing_2 |
| `chasing_2.xml` | Per-axis PID | Yes (pan/tilt/translate/rotate) | Most complete |

Trajectory: `follow-the-ball_1` (skeleton) → `chasing-ball` (PID consolidated) → `chasing1` (adds rotation control) → `chasing_3` (cleanup) → `chasing_2` (per-axis split).

## 10. Representative XML snippet
```xml
<block type="pixy_init"><field name="addrLast">4</field><field name="mode">0</field>
<block type="pixy_setcamerabrightness"><value name="brightness"><block type="variables_get"><field name="VAR">Pixy_Brightness</field>
<block type="main_repeat">
  <block type="pixy_updateblocks">
  <block type="controls_if">
    <block type="pixy_ishasblockkind"><field name="N1">1</field>...
    <block type="variables_set"><field name="VAR">Pixy_X</field>
      <block type="pixy_getblockattr"><field name="attr">10</field>...
    <block type="variables_set"><field name="VAR">error x</field>
      <block type="math_arithmetic"><field name="OP">MINUS</field>...
```
