# self-driving-porche
**Topic:** vision-camera · **Secondary:** robotics-wheels · **Complexity:** advanced · **Author(s):** Camera · **Files:** 1

## Objective
Pixy2 line-follower extended to handle road intersections and signs encoded as Pixy line-barcodes. The robot tracks the main line vector and uses on-track barcodes (codes 0..15) to bias upcoming turns via `pixy_setnextturn`.

## Hardware required
- Pixy2 on head port (line mode, addrLast=4 → 0x54)
- Motor shield (dotDrv) DC outputs and at least one servo (`outservo`)
- Optional gamepad for runtime speed (`GamepadSliderInput`, `isGamepadButtonClicked`)
- OLED + NeoPixel status

## Vision mode
Pixy line-tracking, mode=1. Per tick: `pixy_updatelinemainfeatures` → `pixy_islinevector` → `pixy_getlinevectorattr(attrs 0,10,11,12,13)`. Intersections handled via `pixy_getlinebarcode` literal compares (e.g. ==5, ==6) routing into `pixy_setnextturn(±90)`. `pixy_setdefaultturn(0)` keeps the robot straight at unannounced intersections.

## Control loop
Proportional differential drive on the line-vector midpoint x-error (variables `Kp`, `Ki`, `Kd` declared; the active mix is dominantly Kp). Same formula as `linefollower`: `leftWheel = speed - Kp*error`, `rightWheel = speed + Kp*error`.

## Key blocks used
`pixy_init`, `pixy_setlamp`, `pixy_setled`, `pixy_setdefaultturn`, `pixy_setnextturn`, `pixy_updatelinemainfeatures`, `pixy_islinevector`, `pixy_islinebarcode`, `pixy_getlinevectorattr`, `pixy_getlinebarcode`, `output`, `outputState`, `outservo`, `GamepadSliderInput`, `isGamepadButtonClicked`, `screen_drawline`.

## Files in this family
| File | Author | Blocks | Notes |
|---|---|---|---|
| `xml/porche_intersection_signs_selfdriving.xml` | Camera | 200 | Identical MD5 to the same-named file in `linefollower/` |

> Note: this XML is byte-identical (md5 `de9c436d8e6162a6dab893a9f2f4b2ab`) to `linefollower/xml/porche_intersection_signs_selfdriving.xml`. It is filed twice in the manifest because it functions as both the apex linefollower variant and the standalone intersection-signs demo.

## MCP relevance
Reference for combining Pixy line tracking with barcode-driven path choice. Shows how the Pixy itself acts as a perception co-processor for intersection routing — Tokymaker code only sets hints, the camera firmware decides which line to follow through the intersection.

## Snippet
```
pixy_init addrLast=4 mode=1
pixy_setdefaultturn 0
main_repeat:
  pixy_updatelinemainfeatures
  if pixy_islinevector:
    error = midpoint(x0, x1) - center
    leftWheel  = speed - Kp*error
    rightWheel = speed + Kp*error
    outservo(L, leftWheel); outservo(R, rightWheel)
  barcode = pixy_getlinebarcode(1)
  if barcode == 5: pixy_setnextturn(90)    // sign → left
  if barcode == 6: pixy_setnextturn(-90)   // sign → right
```
