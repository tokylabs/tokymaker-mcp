# pid-exercise
**Topic:** educational-basics · **Secondary:** vision-camera · **Complexity:** advanced · **Author(s):** Ben · **Files:** 1 · **Hero:** yes (see `DEEP.md`)

## Concept taught
Two independent PID loops keep a Pixy2-camera-tracked object centered by driving a pan servo and a tilt servo.

## Hardware required
- Pixy2 camera on sonar port (addrLast=4 → I2C 0x54), CCC mode
- Pan servo on OUT1 (pin 23)
- Tilt servo on OUT3 (pin 25)
- On-head NeoPixel (pin 18) — green when target detected, red when lost
- Touch pads TP1 / TP3 — adjust Pixy camera brightness ±5
- OLED 128×64 — shows current brightness

## Key blocks used
`pixy_init`, `pixy_setcamerabrightness`, `pixy_setlamp`, `pixy_updateblocks`, `pixy_ishasblockkind`, `pixy_getblockattr`, `outservo`, `setserialrgb`, `istouchclicked`, `clear_screen`, `print_screen`, `update_screen`, `procedures_defnoreturn`, `math_arithmetic`, `math_change`, `variables_set`

## Files in this family
| File | Author | Complexity | Notes |
|---|---|---|---|
| `xml/pid_exercise_4.9_ok.xml` | Ben | advanced | 155 blocks; version 4.9 OK |

## What an LLM should learn from this
- **PID control law in Blockly**: `output += Kp·error + Ki·sum_error + Kd·rate_error` — implemented as `math_change` on the servo angle each tick. Gains used: Kp=15, Ki=0.1, Kd=0.1 for pan; tilt uses opposite-sign gains because the camera Y axis is inverted relative to the tilt servo.
- **Error/sum/rate triplet bookkeeping**: each axis stores `Pixy_X`, `Pixy_X_prev`, `error_x`, `sum_error_x`, `rate_error_x`. The error helper procedure computes `error = setpoint(0.5) - measured`, accumulates `sum_error`, and computes `rate_error = error - error_prev`.
- **Detected-vs-lost branch**: `pixy_ishasblockkind(signature=1)` gates the entire control update — only run PID when a target exists, otherwise turn the head LED red.

## Snippet
See `DEEP.md` §8 for the full control-law XML pattern.
