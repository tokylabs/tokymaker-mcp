# Grua — Deep Dive

## 1. Overview
A 3D-printed crane/excavator chassis: a tank-style two-motor base carries a three-servo upper arm (turret yaw, boom pitch, gripper). One operator controls the whole thing from a BLE gamepad — analog sliders move the arm proportionally while the four direction buttons drive the base. A separate pair of buttons toggles the gripper. The program is a single `main_repeat` with no procedures.

## 2. Mechanical model
- Drive: differential, two-motor (M2 + M4) — turning is achieved by reversing one track via `outputState`/`dotMotorDirection`. Speed fixed at 60 % when active, 0 when idle.
- Arm: 3-axis servo chain. Turret (S6) sweeps 0–130°, boom (S7) tilts 120–0° (mapping inverted so SliderB up = boom up), gripper (S8) snaps between 0 and 90°.
- Sensors: none. Pure open-loop teleoperation.

## 3. Control architecture
Input source → mapping → actuator:
- SliderA (gamepad 0..100) → `mapFloat → 0..130 → dotServoSet(S6)` every loop tick.
- SliderB (0..100) → `mapFloat → 120..0 → dotServoSet(S7)` (inverted range).
- Buttons A/B (clicked, edge) → S8 = 0 / 90.
- Buttons UP/DOWN/LEFT/RIGHT (pressing, level) → motor-direction + power-60 combos. Else (none pressing) → both motors power 0.

`isGamepadButtonClicked` is used for the gripper (one-shot edge), `isGamepadButtonPressing` for drive (hold-to-go) — a deliberate split: continuous drive requires level sensing or the bot would only twitch once per press.

## 4. Block-by-block walkthrough
1. `dotdrv_init(battery=2, port=5)` — 7.4 V configuration, motor shield on OUT5.
2. `main_repeat` body, executed every 50 ms:
   - **Turret servo** = `mapFloat(getSlider(0), 0, 100, 0, 130)` → `outservo 66` (S6).
   - **Boom servo** = `mapFloat(getSlider(1), 0, 100, 120, 0)` → `outservo 65` (S7).
   - **Gripper `controls_if` with elseif**: button 0 clicked → S8 = 0; button 1 clicked → S8 = 90.
   - **Forward** (`controls_if` pin 2 pressing): `outputState(63,FALSE) outWrite(63,60); outputState(61,TRUE) outWrite(61,60)`.
   - **Left** (pin 4 pressing): both directions FALSE, M4 power 0 + M2 power 60 (left track stop, right forward → pivot left).
   - **Right** (pin 5 pressing): M4 FALSE@60 + M2 TRUE@0 (right track stop, left forward → pivot right).
   - **Backward** (pin 3 pressing): M4 TRUE@60 + M2 FALSE@60.
   - **Idle** (final `controls_if`): if none of pins 2..5 are pressing → set M4 power 0 AND M2 power 0 to coast-stop.

The idle branch is implemented as `AND(AND(AND(NOT p3, NOT p2), NOT p4), NOT p5)` rather than the more obvious `else` — likely because each direction block is its own top-level `controls_if`, so an else cannot span them.

## 5. Hardware wiring
| Symbol | Pin / ID | Role |
|---|---|---|
| dotDrv | OUT5 | Motor shield link |
| M2 | id=61 | One side of base drive |
| M4 | id=63 | Other side of base drive |
| S6 | id=66 | Turret yaw |
| S7 | id=65 | Boom pitch |
| S8 | id=67 | Gripper |
| Battery | 2 | 7.4 V (2S) |

No OLED, no NeoPixel, no head port use.

## 6. Patterns demonstrated
- **dotDrv proportional servo from slider** (`mapFloat(getSlider(...))`).
- **Inverted slider range** for intuitive vertical mapping.
- **Edge vs level button sensing** mixed in one loop.
- **Differential pivot turn** via direction-state + power 0/60.
- **Explicit idle detector** AND-of-NOTs to substitute for an else across separate if-blocks.

## 7. Gotchas
- Motor power 60 is the dotDrv "just barely moves" threshold for many gearboxes; this is below the 60-cutoff that switches OUTx→shield, but on a shield the `output` block calls `dotMotorSpeed` regardless and 60 is a percent — not the pin-id boundary.
- `outservo` on dotDrv servos: angle is clamped 0..180; supplying mapped ranges outside the servo's physical travel will jam the gear (turret max 130, boom max 120 reflect calibrated travel).
- Idle detector AND-chain must enumerate *every* drive button; adding a fifth drive button silently breaks the auto-stop.
- `dotdrv_init` must be the first top-level block — without it M2/M4 dispatch is undefined.

## 8. MCP authoring guidance
To adapt this to a new chassis:
- Swap battery in `dotdrv_init` to match pack (1=3.7 V, 2=7.4 V, 3=12 V).
- Re-map slider ranges to the new servo's safe travel (measure mechanically, then set min/max in `math_mapinput`).
- Replace M2/M4 with the actual motor IDs (61..63) wired on the shield; mirror the direction-state convention if the motor leads are reversed.
- If adding more drive buttons, extend the idle AND-of-NOTs chain to include them.

To swap the control source from gamepad to Web App: replace `GamepadSliderInput` with `webApp_receive`-backed vars; remember the WA bridge shares slider channels (max 3 receive vars, 0..255 ints).

## 9. Variants
Single file only — no variants in this family.

## 10. Representative XML snippet
```xml
<block type="dotdrv_init"><field name="battery">2</field><field name="port">5</field></block>
<block type="main_repeat"><statement name="repeat_code">
  <block type="outservo"><field name="output_number">66</field>
    <value name="angle"><block type="math_mapinput">
      <field name="input_number">0</field><field name="min">0</field><field name="max">130</field>
    </block></value>
  ...
```
