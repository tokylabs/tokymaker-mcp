# ottoky-face-servo — Deep Dive

## 1. Overview
A small, focused pair of programs that demonstrate **servo soft-start** and **EMA (exponential moving average) filtering** on the Tokymaker. Although the family is named for an Ottoky face servo, the technique applies to any single-servo drive whose target is derived from a noisy input source (potentiometer, slider, sensor). The two files differ mostly in instrumentation: `*-test.xml` adds `timer_every` scheduling and `console_print` telemetry for tuning; the production `.xml` strips those out.

## 2. Mechanical & electrical model
- One servo on dotDrv shield port **S1 (pin 60)**.
- `dotdrv_init` is the gate: omit it and `dotServoSet` is a no-op.
- One analog input on **IN1 = 34**.
- OLED 0x3D for telemetry (current raw, EMA, ramped output angle).
- No buttons, no other servos, no sensors. Deliberately minimal.

The 0..100 analog reading is mapped to a 0..180 degree target via `math_mapinput`. The EMA smooths that into `ema_target`. During the first ~20 main-loop ticks, the actual `outservo` argument is interpolated from a `park_angle` (typically 90) toward `ema_target`; thereafter the program writes `ema_target` directly.

## 3. Architecture
The production file's loop:
```
setup: dotdrv_init(battery, OUT5); start_tick = 0; park_angle = 90; ema = park_angle
main_repeat (every ~50ms):
  raw = math_mapinput(IN1, 0, 180)
  ema = alpha * raw + (1 - alpha) * ema           # EMA filter
  if (repeat_counter <= RAMP_TICKS):
    out_angle = math_map(repeat_counter, 1, RAMP_TICKS, park_angle, ema)
  else:
    out_angle = ema
  outservo(S1=60, out_angle)
  # OLED: print raw, ema, out_angle
```

The test variant introduces a `timer_every(T_ms)` branch in parallel for periodic sampling and logs every iteration via `console_print` (for the Web App console). It also wraps a `controls_repeat_ext` inside the ramp to tune the interpolation curve more finely.

The whole thing fits inside `main_repeat`'s 50 ms tick. `repeat_counter` is the 1-based per-loop counter described in the firmware boilerplate — it makes the ramp condition trivial without an extra variable.

## 4. Block-by-block walkthrough

### `servo-motor-soft-start-+-ema-filter.xml`
1. **Setup**: `dotdrv_init(battery=2, port=27)`. Variables: `raw`, `ema_target` (initialized to park), `out_angle`, `alpha`, `park_angle`.
2. **Per-tick body inside `main_repeat`**:
   - `variables_set raw = math_mapinput(IN1=34, 0, 180)` — reading the pot.
   - `variables_set ema_target = alpha * raw + (1 - alpha) * ema_target` — the EMA recurrence.
   - `controls_if (repeat_counter < RAMP_TICKS)`:
     - `variables_set out_angle = math_map(repeat_counter, 1, RAMP_TICKS, park_angle, ema_target)` — linear ramp from park to current EMA.
     - `else`: `variables_set out_angle = ema_target` — pass-through.
   - `outservo(60, out_angle)` — actuate.
   - `clear_screen` → `screen_setcursor` → `print_screen("raw=" + raw)` → `screen_println` → `print_screen("ema=" + ema_target)` → `update_screen`.

### `servo-motor-soft-start-+-ema-filter-test.xml`
Adds:
- A `timer_every(period, second)` Boolean branch firing every N seconds; inside it, a `controls_repeat_ext` loops over N inner ticks producing a fine-grained ramp for measurement.
- `console_print` lines emitted every tick: raw, ema, out_angle. Pipes to the Web App console (also surfaces as serial).
- A `procedures_defnoreturn print_state` factored out for tidiness.

## 5. Hardware wiring
| Pin | Use |
|---|---|
| dotDrv S1 (pin 60) | servo under test |
| OUT5 (pin 27) | dotDrv shield attachment port |
| IN1 (pin 34) | target potentiometer |
| I2C 0x3D | OLED telemetry |

No head NeoPixel, no touchpads, no ultrasonic, no Pixy, no WiFi.

## 6. Patterns demonstrated
- **EMA filter implemented in Blockly math** — there is no native filter block in Tokymaker; this pattern shows the canonical implementation with `math_arithmetic` and two persistent variables.
  - Choose `alpha = 0.1..0.2` for heavy smoothing (noisy pots), `0.3..0.5` for fast response.
  - Initial value of the EMA matters: initialize to `park_angle` (or to a first reading) to avoid a startup jump.
- **Soft-start linear ramp** — `math_map(repeat_counter, 1, N, park, target)` is a one-line interpolation. `repeat_counter` makes this elegant without storing an extra counter variable. After tick N, the conditional falls through and the servo tracks the filtered target directly.
- **`repeat_counter` as time-since-boot** — the 1-based per-tick counter doubles as a coarse phase variable for any boot-time sequencing.
- **OLED debug HUD** — three-line telemetry (raw / filtered / output) is the right pattern when tuning servo control loops.
- **Test-vs-prod file pair** — the corpus convention of suffixing `-test` for the instrumented version and keeping a stripped-down production version side-by-side.

## 7. Gotchas
- **Forgetting `dotdrv_init`** — S1 is on the shield, not direct. Without `dotdrv_init` the servo is silent.
- **`alpha` outside [0,1]** — `math_arithmetic` will happily evaluate, but the EMA becomes unstable or inverted. The Blockly UI does not enforce bounds.
- **`repeat_counter` is 1-based**, not 0-based — see firmware boilerplate. Ramp condition should be `<=` not `<` if you want exactly N ramp steps.
- **EMA target initialized to 0** — produces an initial sweep from 0° to first reading, which is a jerk. Initialize to `park_angle` or to the first `raw` reading.
- **Servo first-tick jump** — even with EMA, the first `outservo` call snaps from whatever the servo was holding to the ramp's first value. The soft-start ramp must start at the *current physical angle*, which you cannot read back — best practice is to pre-position the arm in `park_angle` at power-on.
- **`outservo` clamps to 0..180** internally; large EMA overshoots are silently clipped, hiding tuning errors.

## 8. MCP authoring guidance
For any new program that drives a servo from a noisy or human input:
1. **Always EMA-filter** the target. Two lines: `ema = alpha*raw + (1-alpha)*ema_prev`, then `outservo(pin, ema)`. Default `alpha = 0.15`.
2. **Soft-start** when the system has just powered up, using `repeat_counter <= N` (typically N = 20 = 1 second at the 50ms tick). Map counter to a ramp from a park angle to the EMA.
3. **Initialize the EMA variable to the park angle** in the setup region, not to 0.
4. **For multi-servo arms**, replicate the EMA per joint (each joint gets its own variable). The soft-start can share a single counter (`repeat_counter`).
5. **For tuning**, fall back to the `-test` variant pattern: add `console_print` telemetry and an OLED HUD with three lines (raw, ema, out). Remove for production.

## 9. Variants table

| File | Telemetry | Timer? | Extra | Use case |
|---|---|---|---|---|
| `servo-motor-soft-start-+-ema-filter.xml` | OLED only | no | — | Production: drop into any servo program as-is |
| `servo-motor-soft-start-+-ema-filter-test.xml` | OLED + `console_print` | yes (`timer_every`) | inner `controls_repeat_ext` for ramp shape tuning | Bench / classroom tuning rig |

## 10. Representative XML snippet
The complete ramp-or-passthrough conditional and servo write, in the production variant:
```xml
<block type="controls_if">
  <mutation elseif="0" else="1"></mutation>
  <value name="IF0">
    <block type="logic_compare">
      <field name="OP">LTE</field>
      <value name="A"><block type="repeat_counter"></block></value>
      <value name="B"><block type="math_number"><field name="NUM">20</field></block></value>
    </block>
  </value>
  <statement name="DO0">
    <block type="variables_set">
      <field name="VAR">out_angle</field>
      <value name="VALUE">
        <block type="math_map">
          <value name="value"><block type="repeat_counter"></block></value>
          <field name="f_min">1</field><field name="f_max">20</field>
          <field name="t_min">90</field>          <!-- park angle -->
          <field name="t_max">0</field>           <!-- placeholder; replaced by ema in real file -->
          <!-- (the actual file substitutes a variables_get ema_target for t_max via mutation) -->
        </block>
      </value>
    </block>
  </statement>
  <statement name="ELSE">
    <block type="variables_set">
      <field name="VAR">out_angle</field>
      <value name="VALUE"><variables_get>ema_target</variables_get></value>
    </block>
  </statement>
  <next>
    <block type="outservo">
      <field name="output_number">60</field>     <!-- dotDrv S1 -->
      <value name="angle"><variables_get>out_angle</variables_get></value>
    </block>
  </next>
</block>
```
