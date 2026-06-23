# tokybot-merchandising
**Topic:** robotics-wheels · **Secondary:** — · **Complexity:** advanced · **Author(s):** root, tokybot · **Files:** 4

## Objective
Tokybot promotional / classroom-demo family. Four small wheeled "Tokybot" / "Tokydroid" programs aimed at trade-show booths and quick demos: a self-driving merchandising shake, a touch-button-and-slider remote, a slider+button BLE-gamepad remote, and the "tokydroid_jiji_ok" finished demo.

## Hardware required
- Tokymaker board with OLED 0x3D
- 2-4 continuous-rotation servos / wheel servos
- BLE gamepad (sliders + buttons) for the remote variants
- Touchpads TP1/TP2 (optional, used by `remote.xml`)
- No dotDrv shield in any file — pure direct-OUTx servo drive

## Mechanical config
- 2-servo wheeled chassis: left wheel on **OUT4=5**, right wheel on **OUT5=27** (for `tokybot_merchandising`, `remote`, `remote_slider_and_buttons`).
- 4-servo chassis on **OUT1=23, OUT2=26, OUT3=25, OUT4=5** for the larger `tokydroid_jiji_ok` (4-wheeled or articulated droid body).
- Analog inputs: IN1=0 / IN2=1 (buttons A/B), IN5=35 (sensor / pot), IN4=39 (sensor / pot).
- Touchpads TP1=12, TP2=14, TP3=13 for remote control.
- BLE: gamepad sliders A=0 / B=1 and 6 buttons (A, B, UP, DOWN, LEFT, RIGHT).

## Key blocks used
`outservo`, `read_input`, `math_map`, `math_mapinput`, `GamepadSliderInput`, `isGamepadButtonClicked`, `isGamepadButtonPressing`, `istouchclicked`, `clear_screen`, `print_screen`, `screen_drawcircle`, `screen_setcursor`, `screen_settextsize`, `update_screen`, `controls_if`, `controls_repeat_ext`, `delayms`, `logic_compare`, `logic_operation`, `math_arithmetic`.

## Files in this family

| File | Author | Blocks | Topology | Behavior |
|---|---|---|---|---|
| `remote_slider_and_buttons.xml` | tokybot | 107 | 2 wheels (OUT4/OUT5) | BLE-slider differential drive + touchpad gestures + OLED HUD |
| `tokydroid_jiji_ok.xml` | tokybot | 70 | 4 servos (OUT1..OUT4) | Finished "tokydroid jiji" demo — gamepad + delay-stepped dance |
| `remote.xml` | tokybot | 31 | 2 wheels | Minimal touchpad-based 2-wheel teleop |
| `tokybot_merchandising.xml` | root | 26 | 2 wheels | Self-running merchandising demo (sensor-driven oscillation) |

## MCP relevance
Demonstrates:
- **Two-wheel differential drive** with continuous-rotation servos mapped 0..100 → 0..180° (stop = 90°, full speed = 0 or 180°).
- **BLE gamepad teleop** via `GamepadSliderInput` (slider A = forward/back, slider B = left/right) and `isGamepadButtonPressing` (D-pad).
- **Touchpad teleop** as a fallback when no BLE gamepad is paired.
- **Booth/promo loop** (`tokybot_merchandising`): senses ambient input and shakes/dances automatically — useful template for any "robot that attracts attention" demo.
- **OLED HUD with circles** (`screen_drawcircle`) to visualize joystick position or wheel speed.

See `DEEP.md` for full breakdown.
