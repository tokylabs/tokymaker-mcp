# TokyRoomba
**Topic:** robotics-wheels · **Secondary:** controllers-gamepad · **Complexity:** advanced · **Author(s):** Ben · **Files:** 1

## Objective
A four-servo-driven floor robot styled as a Roomba: four **continuous-rotation servos** on OUT1..OUT4 act as wheel motors, encoded as a 3-state command per servo (1=CW, 2=stop, 3=CCW, 0=neutral start). The gamepad drives it tank-style; an OLED splash + on-head NeoPixel "breathing" greeting gates the startup, and slider colors light the LED while driving.

## Hardware required
- Tokymaker board, **no motor shield**. All four "wheels" are continuous-rotation servos on native pins:
  - OUT1 (pin 23) = Servo1, OUT2 (pin 26) = Servo2, OUT3 (pin 25) = Servo3, OUT4 (pin 5) = Servo4.
- On-head NeoPixel (pin 18).
- OLED display (0x3D).
- BLE gamepad.

## Control surface
Gamepad. A startup state machine (`Init_Bool → PreStart_bool → Start_bool`) waits for any of buttons A/B/UP/DOWN to be pressed once before entering teleop. After startup:
- Pins 4/5 (LEFT/RIGHT) drive a "rotate" axis on servos 1+4.
- Pins 3/2 (DOWN/UP) drive forward/backward on servos 2+3.
- Pins 0/1 (A/B) snap-rotate all four servos to one extreme together (spin-in-place).
- Sliders A/B set the on-head NeoPixel R and B channels live.

## Key blocks used
`outservo` (state-decoded), `screen_setcursor`/`screen_settextsize`/`print_screen`/`clear_screen`/`update_screen`, `setserialrgb` (on-head pin 18), `isGamepadButtonClicked`, `isGamepadButtonPressing`, `GamepadSliderInput`, `controls_repeat_ext` with `math_single SIN(_cnt_)` for the breathing animation, several `variables_set`/`controls_if/elseif` chains.

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/tokyroomba_v4_mar10.xml` | 254 | v4 — hero of this batch. |

## MCP relevance
Hero example. Only family in the batch using **continuous-rotation servos as the drive train** (no motor shield, no DC motors), and the only one with a full **OLED splash + NeoPixel boot animation + state-gated startup**. See DEEP.md.

## Snippet
```cpp
// Boot breath: sin-modulated blue on the head LED while waiting for gamepad
for (U16 _cnt_=0; _cnt_<180; _cnt_++) {
  delay(5);
  TempVal = sin(_cnt_) * 20;
  serialRgbSet(18, 1, 0, 0, TempVal);
}
// Per-wheel state -> servo angle (continuous-rotation servos)
TempVal = Servo1_State;
if      (TempVal == 1) outWriteServo(23, 0);
else if (TempVal == 2) outWriteServo(23, 90);   // stop
else if (TempVal == 3) outWriteServo(23, 180);
// Live LED color from sliders
serialRgbSet(18, 1, getSlider(0)*0.3, 0, getSlider(1)*0.3);
```
