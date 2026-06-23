# chasing-ball
**Topic:** vision-camera · **Secondary:** robotics-wheels · **Complexity:** advanced · **Author(s):** Ben, Camera · **Files:** 5

## Objective
Build a robot that visually pursues a single-signature target (a colored ball). The robot reads the largest sig-1 block from the Pixy2 each frame, computes an x-error (and sometimes y-error) versus the frame center, and drives differential motors plus a pan/tilt servo gimbal to keep the target centered.

## Hardware required
- Pixy2 on head port (CCC mode, addrLast=4 → 0x54)
- Motor shield (dotDrv): two DC motors via `output` / `outputState`
- Two servos for pan/tilt (`outservo`)
- Touch pad to start/stop (`istouchclicked`)
- OLED + NeoPixel for status

## Vision mode
Pixy CCC, mode=0. Single sig (N1=1). `pixy_updateblocks` per tick, then `pixy_getblockattr(1, 10/11/12)` for x/y/width of the largest block.

## Control loop
Proportional, with PD and PID variants across files. Variables present in all advanced versions: `Kp`, `Ki`, `Kd`, `Error`, `Error_Prev`, `sum_error_x`, `rate_error_x` (separate Pan and Tilt loops in chasing_2 — `Kp_pan`, `Kp_tilt`, `Kp_translate`, `Kp_rotate` and matching Ki/Kd). Error is computed as Pixy_X − center. Output drives pan servo and differential DC motors via `output`/`outputState`.

## Key blocks used
`pixy_init`, `pixy_setlamp`, `pixy_setcamerabrightness`, `pixy_updateblocks`, `pixy_ishasblockkind`, `pixy_getblockattr`, `output`, `outputState`, `outservo`, `istouchclicked`, `procedures_defnoreturn`/`callnoreturn`, `screen_*`, `setserialrgb`.

## Files in this family
| File | Author | Blocks | Notes |
|---|---|---|---|
| `xml/chasing-ball.xml` | Ben | 186 | Single Kp/Ki/Kd, simpler error pipeline |
| `xml/chasing1.xml` | Camera | 229 | Scalar PID, adds `pixy_ishasblockkind` guard |
| `xml/chasing_2.xml` | Camera | 235 | Multi-axis PID: pan/tilt/translate/rotate Kp/Ki/Kd; uses `math_map` |
| `xml/chasing_3.xml` | Camera | 187 | Slimmed PID, single Kp |
| `xml/follow-the-ball_1.xml` | Camera | 175 | Earliest, simpler control; introduces `math_map` |

## MCP relevance
Worked CCC-pursuit progression: shows how the same perception template (sig-1 → x/y/w) is extended from single-axis Kp to per-axis PID (pan, tilt, translate, rotate). Reusable error-from-center recipe; demonstrates `Pixy_Brightness` adaptive lamp control.

## Snippet
```
pixy_init addrLast=4 mode=0
pixy_setlamp 0,0 ; pixy_setcamerabrightness Pixy_Brightness
main_repeat:
  pixy_updateblocks
  if pixy_ishasblockkind(0,0,0,0,1):
    Pixy_X = pixy_getblockattr(1, 10)
    Pixy_Y = pixy_getblockattr(1, 11)
    Error  = Pixy_X - center
    sum_error_x  += Error
    rate_error_x = Error - Error_Prev
    Pan = Kp*Error + Ki*sum_error_x + Kd*rate_error_x
    outservo(pan_pin, Pan) ; output left/right motors via differential mix
    Error_Prev = Error
```
