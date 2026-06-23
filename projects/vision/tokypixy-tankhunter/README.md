# tokypixy-tankhunter
**Topic:** vision-camera · **Secondary:** robotics-wheels · **Complexity:** complex · **Author(s):** Ben · **Files:** 1

## Objective
Ben's "Tank Hunter v5" — a Pixy2-guided robot that visually acquires a target (sig 1), tracks it with a pan/tilt gimbal, and drives a tracked chassis toward it. The 533-block file is the largest pixy-CCC program in the corpus and uses an explicit PID with previous-value bookkeeping, brightness adaptation, and a multi-state mode machine (`Pixy_State`, `HuntMode_State`, `Display_State`).

## Hardware required
- Pixy2 on head port (CCC mode, addrLast=4 → 0x54)
- Motor shield (dotDrv) two DC motors for the tank tracks (`output` / `outputState`)
- Two servos (`outservo`) for pan/tilt gimbal
- Touch pad start/stop (`istouchclicked`)
- OLED + NeoPixel for status

## Vision mode
Pixy CCC, mode=0. Single trained signature filter: `pixy_ishasblockkind(0,0,0,0,1)`. Per tick: `pixy_updateblocks` then `pixy_getblockattr(1, 10/11/12)` for x, y, width.

## Control loop
Explicit PID with proportional, integral, and derivative terms tracked through `Error`, `Error_Prev`, `Pixy_X_prev`, `Pixy_Y_prev`, `Pan_Prev`, `Tilt_Prev`, `Pan_Target`, `Tilt_Target`. State variables: `Pixy_State` (acquired / lost), `HuntMode_State` (search vs pursue), `HuntMode_Speed`, `Motor_SpeedPercentage`, `Distance` (derived from block width attr 12). Constants observed in fields: 0.5, 0.01, 0.5 — consistent with float PID gains. The control outputs drive `outservo` (pan, tilt) and `output`/`outputState` (left/right tracks via `DC_Motor_Left_State`, `DC_Motor_Right_State`).

## Key blocks used
`pixy_init`, `pixy_setlamp`, `pixy_setcamerabrightness`, `pixy_updateblocks`, `pixy_ishasblockkind`, `pixy_getblockattr`, `output`, `outputState`, `outservo`, `istouchclicked`, `logic_compare`, `math_single` (ABS), `math_change`, `console_print`, `screen_println`.

## Files in this family
| File | Author | Blocks | Notes |
|---|---|---|---|
| `xml/tokypixy_v5_tankhunter_20191117.xml` | Ben | 533 | v5; largest pixy program in the corpus |

## MCP relevance
End-to-end Pixy-CCC pursuit with state machine. Shows how to scale beyond `chasing-ball`: search behavior when target lost, target-distance estimation from block width, PID with previous-value scaffolding, console-print-heavy debugging style. Reference for any "pursuit/intercept" project on Tokymaker.

## Snippet
```
pixy_init addrLast=4 mode=0
pixy_setlamp 0,0
main_repeat:
  pixy_updateblocks
  if pixy_ishasblockkind(0,0,0,0,1):
    Pixy_X = pixy_getblockattr(1, 10); Pixy_Y = pixy_getblockattr(1, 11)
    Distance = pixy_getblockattr(1, 12)        // width as distance proxy
    Error = Pixy_X - center
    Pan_Target = Pan_Prev + (Kp * Error + Kd * (Error - Error_Prev)) * 0.5
    outservo(pan, Pan_Target); outservo(tilt, Tilt_Target)
    // tracked-chassis differential mix from Pan_Target + Distance
    output(left_track, ...); outputState(...)
    Error_Prev = Error; Pan_Prev = Pan_Target
    Pixy_State = ACQUIRED
  else:
    Pixy_State = LOST ; enter HuntMode_State search pattern
```
