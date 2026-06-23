# Ottoky Control (Gamepad) — Deep Dive

## 1. Overview
This is the "controller" half of an Ottoky setup. It contains no Ottoky calibration — only the mapping from gamepad inputs to `ottoky_walk` actions and two auxiliary dotDrv servos. The expectation is that the Ottoky body's own program (or an `ottoky_init` block elsewhere) has already configured leg trim. This file is small (32 blocks) and is best understood as a template for any gamepad-driven Ottoky variant.

## 2. Mechanical model
- Locomotion: **Ottoky bipedal walker**, four leg servos managed entirely by the `ottoky_walk` action engine. The user does not address the leg pins directly — only `ottoky_move`/`ottoky_action`/`ottoky_dance` blocks. The walker is parameterized by speed (here always 30 / max 10? — the firmware allows 1..10 and clamps higher; speed=30 is treated as "fast" but may be clamped).
- Auxiliary actuators: S1 (id=60) and S2 (id=61) on dotDrv — likely a head pan + tilt or arm/claw. These are addressed with `outservo` and absolute 0..180 angles.
- No sensors except a leftover `inRead(IN1)` write into S1 at the end of every tick.

## 3. Control architecture
- **Slider channel** writes (level): every tick, `S1 = SliderA`, `S2 = SliderB` — direct 0..100 → 0..100° pass-through (the firmware's `outWriteServo`/`dotServoSet` accept 0..180 but slider value tops at 100, so the servo only sweeps two-thirds of its travel).
- **Button channel** writes (edge): A→S1=0, B→S2=180 snap two servos to extremes; UP/DOWN/LEFT/RIGHT each trigger one `ottoky_walk` action with speed 30.
- The last block in the loop unconditionally writes `S1 = inRead(IN1)` — this *overrides* the SliderA write earlier in the same tick. Probably a debug remnant; behaviour to call out when porting.

`isGamepadButtonClicked` (edge) is used for all six buttons — including walking. Edge semantics mean a single press triggers one walk action; holding the button does **not** repeat. To make holding the button walk continuously, swap to `isGamepadButtonPressing`.

## 4. Block-by-block walkthrough
1. `dotdrv_init battery=1 port=5` (3.7 V).
2. `main_repeat`:
   - `outservo S1 = GamepadSliderInput(0)`.
   - `outservo S2 = GamepadSliderInput(1)`.
   - `if isGamepadButtonClicked(0) → outservo S1 = 0`.
   - `if isGamepadButtonClicked(1) → outservo S2 = 180`.
   - `if isGamepadButtonClicked(2) → ottoky_walk(forward, 30)`.
   - `if isGamepadButtonClicked(3) → ottoky_walk(backward, 30)`.
   - `if isGamepadButtonClicked(5) → ottoky_walk(turnRight, 30)`.
   - `if isGamepadButtonClicked(4) → ottoky_walk(turnLeft, 30)`.
   - `outservo S1 = inRead(IN1)` — leftover.
3. End loop (firmware appends `delay(50)`).

## 5. Hardware wiring
| Symbol | dotDrv id | Role |
|---|---|---|
| dotDrv | OUT5 | Shield |
| S1 | 60 | Aux servo A (overridden by IN1 at end of loop) |
| S2 | 61 | Aux servo B |
| Ottoky legs | (managed by `ottoky_*` blocks) | Implicit — requires prior `ottoky_init` |
| IN1 | 34 | Analog input piped into S1 |
| Gamepad | BLE | Control source |

## 6. Patterns demonstrated
- **Slider → servo pass-through** without `math_mapinput` (raw 0..100).
- **Click-edge walk trigger** vs press-level (caveat: changes long-press behaviour).
- **Mixed control sources in one program** (gamepad + analog input).
- **Implicit Ottoky pairing** — the controller relies on `ottoky_init` from a companion program.

## 7. Gotchas
- **Missing `ottoky_init`**: the program emits `ottoky_walk()` calls without configuring leg trim. The action engine will run with default trims (90°) which may not match the physical bot. The recommended pattern is to include `ottoky_init` once at the top, with the same trim values used during calibration.
- `ottoky_*` uses timer IDs 0 and 1 — any `timer_every` block added to this program starts at ID 2.
- `ottoky_walk` is **blocking** — it runs the action to completion before the loop continues. Holding multiple buttons does not blend gaits.
- The slider→servo writes use the raw 0..100 value as a servo angle; insert a `math_mapinput` to span 0..180 if full sweep is wanted.
- The trailing `outservo S1 = inRead(IN1)` will always over-write the SliderA value (and any button-A snap). Remove for clean slider behaviour.
- Gamepad slider channel is **shared** with `webApp_receive`; if you add a Web App typed bridge, slider readings will be hijacked by the assignment ordering.

## 8. MCP authoring guidance
- To make this controller standalone-safe, prepend `ottoky_init(lk, rk, lf, rf, port)` with the actual trim values measured for the target Ottoky.
- To enable continuous walking (hold-to-walk), swap `isGamepadButtonClicked` to `isGamepadButtonPressing` on pins 2..5. Note: each call to `ottoky_walk` plays one step; pressing pattern will produce a step train.
- To repurpose the aux servos as e.g. arms with named gestures, replace the slider writes with click-buttons that set named pose constants.
- To run the same controller off the Web App typed bridge: bind two `webApp_receive` vars to "x" and "y", map them to S1/S2; use a third var as a discrete walking command (1=fwd, 2=back, 3=left, 4=right) and select in a `controls_if/elseif` chain.

## 9. Variants
Single file. The Ottoky-walker family contains many calibration-side variants — this controller is intended to pair with any of them.

## 10. Representative XML snippet
```xml
<block type="dotdrv_init"><field name="battery">1</field><field name="port">5</field></block>
<block type="main_repeat"><statement name="repeat_code">
  <block type="outservo"><field name="output_number">60</field>
    <value name="angle"><block type="GamepadSliderInput"><field name="input_number">0</field></block></value>
    <next><block type="outservo"><field name="output_number">61</field>
      <value name="angle"><block type="GamepadSliderInput"><field name="input_number">1</field></block></value>
      <next><block type="controls_if">
        <value name="IF0"><block type="isGamepadButtonClicked"><field name="pin">2</field></block></value>
        <statement name="DO0">
          <block type="ottoky_move"><field name="action">0</field>
            <value name="speed"><block type="math_number"><field name="NUM">30</field></block></value>
          </block>
        </statement>
      ...
```
