# Ottoky Eyes — Deep Dive

## 1. Overview
Three programs that animate eyes/face on the OLED 128x64. `parpado.xml` (46 blocks) is the minimum-viable single-eye-blink demo. `face-5.xml` (165 blocks, by author "face") is a complete two-eye animated face with idle motion. `eyes_aftercam.xml` (687 blocks, by tracy) is the integrated robot: eyes + Pixy camera object tracking + servo head turn.

## 2. Visual model
- The OLED is a 128x64 monochrome pixel buffer rendered offscreen, then flushed via `print_screen` + `update_screen`.
- Each eye is a composite of two filled circles: outer (sclera) light, inner (pupil) dark. Pupil offset (dx, dy) is the chief animation parameter — it can track a target or oscillate idly.
- Blink = a temporary horizontal band drawn over the eye that shrinks vertically over a few frames, then re-expands.
- In `eyes_aftercam`, a third element — a Pixy-detected target's centroid — drives both pupil offset and servo head turn.

## 3. Architecture
Render loop:
```
main_repeat:
  read inputs (Pixy / analog / time)
  update state (pupil_dx, pupil_dy, blink_progress, mouth_state)
  clear_screen
  draw_left_eye(state)
  draw_right_eye(state)
  draw_mouth(state)   # face-5, eyes_aftercam
  print_screen
  update_screen
  optionally: outservo(servo_pin, head_angle)
```
The double-buffer pattern is essential: drawing each shape into the OLED's RAM buffer is cheap; pushing to I2C is the slow part. Calling `update_screen` once per frame keeps refresh ~30 fps.

## 4. Block-by-block — `parpado` (eyelid)
- `read_input` returns a 0..1023 analog level.
- `math_change` advances an angle variable.
- `screen_drawcircle(cx, cy, r)` for the eye outline (just the ring).
- `screen_drawline` for the eyelid: a chord across the eye whose y-coordinate sweeps from cy-r (open) to cy (closed) and back.
- `update_screen` after.

## 4b. Block-by-block — `face-5`
- Two eye positions (left, right). Idle motion: pupil_dx, pupil_dy oscillate via sin or random small steps.
- Periodic blink: every ~3-5 s, blink_progress ramps 0 → 1 → 0 over ~150 ms.
- Mouth: a `screen_drawline` arc parameterised by mood variable (happy = upturned, neutral = flat, sad = downturned).
- `print_screen` + `update_screen` per frame.

## 4c. Block-by-block — `eyes_aftercam`
- `pixy_init` once at boot.
- `dotdrv_init` for the motor shield (servo channel).
- Loop:
  - `pixy_updateblocks` to refresh detection.
  - `if pixy_ishasblockkind(target_sig)`: `pixy_getblockattr(0, "x")`, `pixy_getblockattr(0, "y")` to get centroid.
  - Map centroid x to (a) `pupil_dx` (eye tracks), and (b) `outservo(pan_pin, angle)` (head turns slowly toward target).
  - `pixy_setlamp(on/off)`, `pixy_setled(r,g,b)` for camera-status lighting.
  - Draw eyes as in `face-5`.
- Blink choreography is interspersed (every few seconds).

## 5. Hardware wiring
- OLED is internal I2C, no wiring needed.
- Pixy camera connects via the Pixy-compatible cable; `pixy_init` sets it up. Lamp/LED are on the Pixy itself, controlled with `pixy_setlamp`/`pixy_setled`.
- Servos: motor shield required. `dotdrv_init` initialises it; `outservo(channel, angle)` writes angle.
- The on-head NeoPixel (pin 18) and 8x8 matrix are not used by this family — it's an OLED-only graphics demo.

## 6. Patterns demonstrated
- **Double-buffer flush**: write all shapes, then `print_screen` + `update_screen` once. Doing per-shape flushes would drop FPS below usable.
- **Composite eye = filled-circle stack**: sclera fillcircle, then pupil fillcircle (with `INVERSE` colour or by drawing over with the background).
- **Pupil tracking**: pupil offset clamped to (sclera_r - pupil_r) so the pupil never escapes the eye.
- **Blink as a band sweep**: simpler than animating eyelid curves; visually adequate.
- **Vision → pupil + servo**: same input drives two outputs (digital expressive + physical motion).
- **Sin/random idle motion**: when no Pixy target, eyes wander gently.

## 7. Gotchas
- **`update_screen` must be called every frame** to actually display. `print_screen` alone updates the buffer but doesn't push to I2C in all firmware versions; pair them.
- **`clear_screen` is required** at the start of every frame — the pixel buffer is persistent.
- **OLED I2C bandwidth caps the frame rate** to about 30 fps. Don't draw more than necessary; minimise per-frame primitives.
- **Pupil clamping**: forgetting to clamp the pupil offset causes the pupil to draw partially outside the sclera, breaking the illusion.
- **Pixy block index**: `pixy_getblockattr(0, …)` reads the first detected block. If detection is noisy, the "first" block can flicker between targets; filter by signature with `pixy_ishasblockkind` first.
- **Servo pin vs pan/tilt mapping**: the motor shield channel for the pan servo is wiring-dependent. Verify by sweeping the servo with a small angle range before integrating.

## 8. MCP authoring guidance — new emote
- Define `mood` enum (happy, sad, surprised, angry, sleepy).
- Map each mood to `(pupil_size_r, eye_open_fraction, mouth_curve_amplitude, idle_motion_amplitude)`.
- In the render loop, branch on `mood` before drawing.
- New blink choreography: ramp blink_progress 0 → 1 over ~75 ms, hold 50 ms, ramp back 0 in 75 ms — total ~200 ms for a natural blink.

To couple to a different sensor:
- Replace `pixy_*` calls with `read_input(distance)` or accelerometer reads; map the value to pupil offset / mood transitions.

## 9. Variants table
| Variant | File | Notes |
|---------|------|-------|
| Single eyelid | `parpado.xml` | Minimal blink demo |
| Two-eye face | `face-5.xml` | Idle motion + mouth |
| Camera-tracking robot | `eyes_aftercam.xml` | Pixy + servo + face |

## 10. Representative XML snippet
```xml
<block type="screen_fillcircle">
  <value name="X"><block type="math_arithmetic"><field name="OP">ADD</field>
    <value name="A"><block type="variables_get"><field name="VAR">eye_left_cx</field></block></value>
    <value name="B"><block type="variables_get"><field name="VAR">pupil_dx</field></block></value>
  </block></value>
  <value name="Y">...</value>
  <value name="R"><block type="variables_get"><field name="VAR">pupil_r</field></block></value>
  <value name="COLOR"><block type="math_number"><field name="NUM">0</field></block></value>
</block>
```
