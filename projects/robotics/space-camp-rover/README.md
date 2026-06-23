# Space Camp Rover
**Topic:** robotics-wheels · **Secondary:** controllers-gamepad · **Complexity:** intermediate · **Author(s):** root · **Files:** 1

## Objective
Curriculum rover used at the 2022 online Space Camp: two-motor differential drive on the dotDrv shield + a pan/tilt servo head + a third utility servo, all driven from the BLE gamepad.

## Hardware required
- Tokymaker + **dotDrv motor shield** (OUT5, battery 1 = 3.7 V).
- **2 DC motors**: M1 (id=60) + M3 (id=62) — drive.
- **3 servos** on shield: S1 (id=60), S2 (id=61), S3 (id=62) for pan, tilt, and a tool. Note the same logical ids 60/61/62 are used for motors via `output` and for servos via `outservo` — dotDrv dispatches on block type.
- BLE gamepad.

## Control surface
Gamepad. Direction buttons (pins 2/3/4/5) call procedures `forward/backwards/left/right` from a `controls_if/elseif×3/else→stop` chain. Sliders A/B drive two servos through narrow mapped ranges (slider A→100..140°, slider B→0..60°) — i.e. trim/aim a head. Buttons A/B (pins 0/1) set the third servo to 0° / 50° as a "grab/release".

## Key blocks used
`dotdrv_init`, `procedures_defnoreturn` (forward/backwards/left/right/stop), `procedures_callnoreturn`, `outputState`, `output`, `outservo`, `math_mapinput`, `isGamepadButtonPressing`, `isGamepadButtonClicked`, `variables_set` (speed=40).

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/online-space-camp-2022-rover.xml` | 67 | Single version. |

## MCP relevance
First example in this batch that **factors motion into named procedures** — a clean refactor of the metal-body pattern. The `speed` variable demonstrates a single tunable constant across all drive routines.

## Snippet
```cpp
void forward()  { dotMotorDirection(0,true);  dotMotorDirection(2,true);
                  dotMotorSpeed(0,speed);     dotMotorSpeed(2,speed); }
void left()     { dotMotorDirection(0,false); dotMotorDirection(2,true);
                  dotMotorSpeed(0,speed);     dotMotorSpeed(2,speed); }
// ...stop() sets both speeds to 0.
for (;;) {
  if      (isRemoteBtnPressing(2)) forward();
  else if (isRemoteBtnPressing(3)) backwards();
  else if (isRemoteBtnPressing(4)) left();
  else if (isRemoteBtnPressing(5)) right();
  else                              stop();
  outWriteServo(60, mapFloat(getSlider(0),0,100,100,140));   // head pan
  outWriteServo(61, mapFloat(getSlider(1),0,100,0,60));      // head tilt
  if (isRemoteBtnClicked(0)) outWriteServo(62, 0);
  if (isRemoteBtnClicked(1)) outWriteServo(62, 50);
  delay(50);
}
```
