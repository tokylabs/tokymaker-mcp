# Grua (3D-printed crane)
**Topic:** robotics-arm · **Secondary:** controllers-gamepad · **Complexity:** intermediate · **Author(s):** root · **Files:** 1

## Objective
Gamepad-operated lifting crane: two sliders drive a turret servo and a boom/elevation servo, gamepad buttons toggle a gripper servo and drive a tracked/wheeled base bidirectionally via the dotDrv motor shield.

## Hardware required
- Tokymaker board + **dotDrv motor shield** (OUT5, 7.4 V `battery=2`).
- **3 servos** on the shield: S6 (turret), S7 (boom), S8 (gripper) — logical IDs 66/65/67.
- **2 DC motors** on the shield: M2 (output_number=61) and M4 (output_number=63) for the chassis.
- BLE gamepad.

## Control surface
Gamepad only. SliderA → turret angle (0..130), SliderB → boom angle (120..0, inverted). Buttons A/B → gripper open/close (0/90). Buttons UP/DOWN/LEFT/RIGHT → drive forward, backward, left, right, with an explicit "all four released" else-branch that pulses both motors at power 0 (idle).

## Key blocks used
`dotdrv_init`, `outservo` (S6/S7/S8), `output`/`outputState` (M2/M4), `GamepadSliderInput` via `math_mapinput`, `isGamepadButtonClicked`, `isGamepadButtonPressing`, nested `controls_if`, `logic_operation` AND of four `logic_negate isGamepadButtonPressing` (idle detector).

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/3d-printed-robot-grua-basic-remote-operation.xml` | 73 | Single canonical version. |

## MCP relevance
Hero example for "servo arm + dotDrv drive train + gamepad" — shows both slider→servo proportional control and button→discrete-motor control in one program, plus the "no-button-pressed = stop" idle pattern using a 4-way AND-of-NOTs.

## Snippet
```cpp
// Sliders → turret + boom (continuous)
dotServoSet(6, mapFloat(getSlider(0),0,100.0,0,130));   // S6 turret
dotServoSet(5, mapFloat(getSlider(1),0,100.0,120,0));   // S7 boom (inverted)
// Buttons A/B → gripper discrete
if (isRemoteBtnClicked(0)) dotServoSet(7, 0);
else if (isRemoteBtnClicked(1)) dotServoSet(7, 90);
// UP/DOWN/LEFT/RIGHT → motors
if (isRemoteBtnPressing(2)) { dotMotorDirection(3,false); dotMotorSpeed(3,60);
                              dotMotorDirection(1,true);  dotMotorSpeed(1,60); }
// ... (back/left/right branches similar) ...
// Idle: none pressed → both motors to power 0
if (!isRemoteBtnPressing(3) && !isRemoteBtnPressing(2)
 && !isRemoteBtnPressing(4) && !isRemoteBtnPressing(5)) {
  dotMotorSpeed(3,0); dotMotorSpeed(1,0);
}
```
