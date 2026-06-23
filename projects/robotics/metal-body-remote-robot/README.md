# Metal-body remote robot
**Topic:** robotics-wheels · **Secondary:** controllers-gamepad · **Complexity:** intermediate · **Author(s):** root · **Files:** 1

## Objective
Two-motor wheeled robot with a metal chassis, driven by the BLE gamepad's direction buttons. Pure teleoperation — no sensors, no arm, no display.

## Hardware required
- Tokymaker + **dotDrv motor shield** (OUT5, battery 1 = 3.7 V).
- **2 DC motors** on the shield: M1 (id=60) and M3 (id=62) → differential drive.
- BLE gamepad.

## Control surface
Gamepad only. Buttons UP / DOWN / LEFT / RIGHT (pins 2/3/4/5) using `isGamepadButtonPressing`. A single `controls_if/elseif×3/else` chain selects the active motion; the `else` branch stops both motors when no button is held.

## Key blocks used
`dotdrv_init`, `outputState`, `output`, `isGamepadButtonPressing`, `controls_if` with mutator `elseif="3" else="1"`.

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/metal-body-remote-robot.xml` | 43 | Single version. |

## MCP relevance
Minimal-viable differential-drive teleop — the textbook pattern. Useful as the "hello world" template for any two-motor chassis on dotDrv.

## Snippet
```cpp
dotDrvStart(1);   // 3.7 V
for (;;) {
  if      (isRemoteBtnPressing(2)) { dotMotorDirection(0,false); dotMotorSpeed(0,70);
                                     dotMotorDirection(2,false); dotMotorSpeed(2,70); } // forward
  else if (isRemoteBtnPressing(3)) { dotMotorDirection(0,true);  dotMotorSpeed(0,70);
                                     dotMotorDirection(2,true);  dotMotorSpeed(2,70); } // backward
  else if (isRemoteBtnPressing(4)) { dotMotorDirection(0,false); dotMotorSpeed(0,70);
                                     dotMotorDirection(2,false); dotMotorSpeed(2,0);  } // left
  else if (isRemoteBtnPressing(5)) { dotMotorDirection(0,false); dotMotorSpeed(0,0);
                                     dotMotorDirection(2,false); dotMotorSpeed(2,70); } // right
  else { dotMotorSpeed(0,0); dotMotorSpeed(2,0); }                                       // stop
  delay(50);
}
```
