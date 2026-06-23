# pid-exercise — Deep Dive

## 1. Overview & teaching goal
A Pixy2 camera mounted on a pan/tilt mechanism tracks a colored object (signature 1). Two independent PID loops drive the pan servo (OUT1) and tilt servo (OUT3) to keep the object centered in the camera frame. Touch pads adjust camera exposure live, the on-head NeoPixel signals "target acquired" (green) / "target lost" (red), and the lamp turns on automatically when the rig tilts down past 45°. This is the reference implementation for any future closed-loop control project on the Tokymaker.

## 2. Pattern documented — the PID idiom in Blockly
At every loop tick, for each axis:

```
measured  = pixy_getblockattr(index=1, attr=10 or 11)   # X or Y, 0..1 range
error     = setpoint - measured                          # setpoint = 0.5 (frame center)
sum_error += error                                       # I term accumulator
rate_error = error - error_prev                          # D term
output_delta = Kp·error + Ki·sum_error + Kd·rate_error
servo_angle += output_delta                              # math_change on the angle
error_prev  = error    # done implicitly via Pixy_X_prev = Pixy_X at end of loop
```

Then `outservo(pin, servo_angle)` writes the new angle. The angle is clamped with `if angle > 180: angle = 180 / if angle < 0: angle = 0` between the PID update and the servo write.

Gains (pan): `Kp=15`, `Ki=0.1`, `Kd=0.1` — large Kp because Pixy X/Y come back as small 0..1 values (after the firmware's internal scaling) so the multiplier brings them into the 0..180 servo domain.

Gains (tilt): `Kp=-10`, `Ki=-0.5`, `Kd=-0.1` — negative because the Pixy Y axis grows downward while the tilt servo angle grows the camera-up direction; sign inversion swaps the feedback direction.

## 3. Block-by-block walkthrough

### Setup (top-level, runs once at program start)
1. `Pixy_Brightness = 60` — initial exposure.
2. `pixy_init(addrLast=4, mode=CCC)` → I2C 0x54, color-connected-components mode.
3. `pixy_setcamerabrightness(Pixy_Brightness)`.
4. `pixy_setlamp(up=0, low=0)` — both lamps off.
5. State init: `Pan=90`, `Tilt=45`, `Error=0`, `Error_Prev=0`, `Kp=15`, `Ki=0.1`, `Kd=0.1`, `t=1`, `sum_error_x=0`.
6. `clear_screen`.

### Main loop (`main_repeat`, every ~25 ms + the 50 ms `main_repeat` tick)
1. `pixy_updateblocks` — refresh the block list. **Required** before any `pixy_getblockattr`.
2. `clear_screen` then `print_screen(Pixy_Brightness)` — show current exposure.
3. **Brightness controls**:
   - `if istouchclicked(TP1)`: `Pixy_Brightness -= 5`, `pixy_setcamerabrightness`, `update_screen`.
   - `if istouchclicked(TP3)`: `Pixy_Brightness += 5`, `pixy_setcamerabrightness`, `update_screen`.
4. **PID block**, gated by `if pixy_ishasblockkind(signature=1)` (target present):
   - `call Pan error calculation` (procedure — see below)
   - `Pan += error_x·Kp + sum_error_x·Ki + rate_error_x·Kd`
   - `outservo(OUT1=pin23, Pan)`
   - `call Tilt error calculation`
   - `Tilt += error_y·(-10) + sum_error_y·(-0.5) + rate_error_y·(-0.1)`
5. **LED status**: if target present → set head NeoPixel green (0,5,0); also stash `Pixy_X_prev = Pixy_X`, `Pixy_Y_prev = Pixy_Y` for next tick's rate term. Else → red (5,0,0).
6. **Angle clamping** (two `if/elseif` chains): `Pan` clamped to 0..180, `Tilt` clamped to 0..180.
7. `outservo(OUT3=pin25, Tilt)`.
8. **Auto-lamp**: `if Tilt < 45: pixy_setlamp(up=1, low=0)` else `pixy_setlamp(0,0)` — lights up when looking down.
9. `delay 25 ms`.

### Procedure `Pan error calculation`
```
Pixy_X     = pixy_getblockattr(index=1, attr=10)   # block X
error_x    = 0.5 - Pixy_X                          # setpoint = center
sum_error_x += error_x
rate_error_x = error_x - Pixy_X_prev               # ⚠ uses prev measurement, not prev error
```

### Procedure `Tilt error calculation`
Same shape but `attr=11` (Y) and writes `Pixy_Y`, `error_y`, `sum_error_y`, `rate_error_y`. Also pushes `console_print(pixy_getblockattr(1,11))` for telemetry / tuning.

## 4. Hardware wiring
- Sonar port: Pixy2 camera, I2C addr 0x54.
- OUT1 (pin 23): pan servo.
- OUT3 (pin 25): tilt servo.
- Pin 18 on-head: status NeoPixel.
- TP1 (pin 12), TP3 (pin 13): exposure trim.
- OLED 128×64 over I2C 0x3D.

## 5. Why this matters for the MCP
Any robotics or balancing project (line-follower, ball-and-beam, gimbal, two-wheel balancer) will need this exact PID skeleton. Recognising the `error / sum_error / rate_error / Kp Ki Kd / math_change(angle)` quintet is the highest-leverage idiom on the platform for control problems.

Higher-level patterns that build on this:
- **Line-follower PID** — replace `pixy_getblockattr(X)` with line-vector X from `pixy_getlinevectorattr`.
- **Bang-bang to PID upgrade** — the `if error > 0 / else` pattern in beginner code maps onto the same control loop with Kp only.
- **Cascaded PID** — one loop's output becomes another's setpoint (e.g., position loop feeding a velocity loop).

## 6. Gotchas
- `rate_error_x = error_x - Pixy_X_prev` is technically `error - prev_measurement`, not `error - prev_error`. Numerically equivalent only when the setpoint is constant (which it is here: 0.5). Don't blindly copy this if you ever vary the setpoint.
- `sum_error_x` is never bounded — long target absences can let it wind up. Real systems would clamp it.
- `pixy_updateblocks` must run **before** `pixy_ishasblockkind` and `pixy_getblockattr` in the same tick — they read cached state.
- `pixy_setlamp` and `pixy_setcamerabrightness` should not be called every tick at high rate; the touch-pad gate already prevents that for brightness, but the auto-lamp toggle fires every tick — fine in practice but worth noting.
- Touchpads use `istouchclicked` (edge), not `istouchpressing` — one increment per click.
- `pixy_init(mode=0)` is CCC mode. Switching to line mode (`mode=1`) would break this program because Pixy returns line vectors, not blocks.

## 7. Variants table
| File | Notes |
|---|---|
| `xml/pid_exercise_4.9_ok.xml` | Sole file; manifest tags as "OK / working". No earlier broken versions in the corpus. |

## 8. Representative XML snippet (the Pan PID update)
```xml
<block type="math_change">
  <field name="VAR" variabletype="">Pan</field>
  <value name="DELTA">
    <block type="math_arithmetic"><field name="OP">ADD</field>
      <value name="A">
        <block type="math_arithmetic"><field name="OP">MULTIPLY</field>
          <value name="A"><block type="variables_get"><field name="VAR">error x</field></block></value>
          <value name="B"><block type="variables_get"><field name="VAR">Kp</field></block></value>
        </block>
      </value>
      <value name="B">
        <block type="math_arithmetic"><field name="OP">ADD</field>
          <value name="A">
            <block type="math_arithmetic"><field name="OP">MULTIPLY</field>
              <value name="A"><block type="variables_get"><field name="VAR">sum_error_x</field></block></value>
              <value name="B"><block type="variables_get"><field name="VAR">Ki</field></block></value>
            </block>
          </value>
          <value name="B">
            <block type="math_arithmetic"><field name="OP">MULTIPLY</field>
              <value name="A"><block type="variables_get"><field name="VAR">rate_error_x</field></block></value>
              <value name="B"><block type="variables_get"><field name="VAR">Kd</field></block></value>
            </block>
          </value>
        </block>
      </value>
    </block>
  </value>
</block>
```
