# Ottoky Control (Gamepad)
**Topic:** controllers-gamepad · **Secondary:** robotics-walker · **Complexity:** intermediate · **Author(s):** Ben · **Files:** 1

## Objective
Generic gamepad controller for an **Ottoky bipedal** robot mounted on the dotDrv shield. The two gamepad sliders directly aim S1 + S2 (e.g., a head or arm), buttons A/B snap two of the servos to extremes (open/close gesture), and the four direction buttons call `ottoky_move` walking actions (forward/backward/left/right).

## Hardware required
- Tokymaker + **dotDrv motor shield** (OUT5, battery 1 = 3.7 V).
- **Ottoky** walker initialised on the shield. The program does not include an explicit `ottoky_init` block — `ottoky_move` will fail without one; this file expects to be paired with a calibration/init companion program.
- 2 dotDrv servos S1 (id=60), S2 (id=61) for aux actuators driven by sliders/buttons.
- BLE gamepad.

## Control surface
Gamepad only:
- SliderA → `outservo S1 = getSlider(0)` (0..100° directly, no map block).
- SliderB → `outservo S2 = getSlider(1)`.
- Button A clicked → `outservo S1 = 0`.
- Button B clicked → `outservo S2 = 180`.
- UP clicked → `ottoky_walk(forward, 30)`.
- DOWN clicked → `ottoky_walk(backward, 30)`.
- LEFT clicked → `ottoky_walk(turnLeft, 30)`.
- RIGHT clicked → `ottoky_walk(turnRight, 30)`.
- (Trailing block) `outservo S1 = inRead(IN1)` — appended at the end of the loop, presumably leftover wiring of an analog input to S1 each tick (overrides the earlier slider write).

## Key blocks used
`dotdrv_init`, `outservo`, `GamepadSliderInput`, `isGamepadButtonClicked`, `ottoky_move` (actions 0/1/2/3 at speed 30), `read_input`, `controls_if`.

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/ottoky-control.xml` | 32 | Single version. |

## MCP relevance
Hero — the canonical "gamepad → ottoky_move + aux servos" mapping. Useful as the controller template that pairs with any Ottoky walker variant. See DEEP.md.

## Snippet
```cpp
dotDrvStart(1);
for (;;) {
  dotServoSet(0, getSlider(0));   // S1 = SliderA
  dotServoSet(1, getSlider(1));   // S2 = SliderB
  if (isRemoteBtnClicked(0)) dotServoSet(0, 0);
  if (isRemoteBtnClicked(1)) dotServoSet(1, 180);
  if (isRemoteBtnClicked(2)) ottoky_walk(0 /*forward*/, 30);
  if (isRemoteBtnClicked(3)) ottoky_walk(1 /*backward*/, 30);
  if (isRemoteBtnClicked(5)) ottoky_walk(3 /*turnRight*/, 30);
  if (isRemoteBtnClicked(4)) ottoky_walk(2 /*turnLeft*/, 30);
  dotServoSet(0, inRead(34));     // IN1 — leftover override of S1
  delay(50);
}
```
