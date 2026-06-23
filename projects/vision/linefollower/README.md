# linefollower
**Topic:** vision-camera · **Secondary:** robotics-wheels · **Complexity:** advanced · **Author(s):** Camera, linefollower · **Files:** 5

## Objective
Five line-follower implementations spanning two sensor modalities (IR analog array vs Pixy2 line mode) and two motor types (DC via motor shield vs continuous-rotation servo). The family is the side-by-side reference for choosing perception + actuator combinations on Tokymaker.

## Hardware required
- IR variants: 4 IR analog sensors (`read_input` on 4 lines), threshold logic, motors (DC or servo). No camera.
- Pixy variants: Pixy2 on head port (line mode, addrLast=4 → 0x54), DC or servo motors.
- Optional: gamepad (`GamepadSliderInput`, `isGamepadButtonClicked`) for runtime speed override in camera files; touch pad for start/stop in IR files.
- OLED + NeoPixel for debug in camera files.

## Vision mode
- IR files (`linefollower_kp_dc_motors.xml`, `linefollower_ir_kp_servo_motors.xml`): no camera. Four analog reads (`light1..light4`) compared against thresholds (`LT 5` = black, `EQ 100` = white range used in the file) to compute an integer error.
- Pixy files (`linefollower.xml`, `linefollower__camera.xml`, `porche_intersection_signs_selfdriving.xml`): `pixy_init` mode=1, `pixy_updatelinemainfeatures` per tick, vector endpoints from `pixy_getlinevectorattr(attrs 10,11,12,13,0)`, barcode events via `pixy_getlinebarcode`. Steering hints set with `pixy_setdefaultturn(0)` / `pixy_setnextturn(±90)`.

## Control loop
Proportional. All five files use the variable `Kp` (camera files also expose `Ki`, `Kd` but the active law is dominantly P). Error = (IR-weighted sum) for IR files, or = `((x0 + x1)/2) - frame_center` for camera files. Output is differential left/right speed: `leftWheel = speed - kp*error`, `rightWheel = speed + kp*error`. Servo variants emit via `outservo` (continuous rotation), DC variants via `output`+`outputState`.

## Key blocks used
IR: `read_input`, `logic_compare`, `logic_operation`, `outservo`, `output`, `istouchclicked`, `repeat_until`, `main_repeat`.
Pixy: `pixy_init`, `pixy_updatelinemainfeatures`, `pixy_islinevector`, `pixy_islinebarcode`, `pixy_getlinevectorattr`, `pixy_getlinebarcode`, `pixy_setdefaultturn`, `pixy_setnextturn`, `pixy_setled`, `pixy_setlamp`, `outservo`, `output`, `outputState`.

## Files in this family
| File | Author | Blocks | Sensor | Motors | Notes |
|---|---|---|---|---|---|
| `xml/porche_intersection_signs_selfdriving.xml` | linefollower | 200 | Pixy line | Mixed | Adds barcode-driven turn hints (parent of `self-driving-porche`) |
| `xml/linefollower.xml` | Camera | 199 | Pixy line | Servo | `outservo` differential |
| `xml/linefollower_kp_dc_motors.xml` | Camera | 193 | IR x4 | DC via dotDrv | Threshold logic, Kp |
| `xml/linefollower__camera.xml` | Camera | 192 | Pixy line | Servo + gamepad | `GamepadSliderInput` for live speed |
| `xml/linefollower_ir_kp_servo_motors.xml` | linefollower | 169 | IR x4 | Continuous-rotation servo | Same as DC version but servo output |

## MCP relevance
The "modality matrix" of Tokymaker line following. Demonstrates that the same error → differential-mix → motor recipe works for IR or Pixy, DC or servo — only the error computation and output block differ. Anchors how to teach progressive sensor replacement.

## Snippet (Pixy variant)
```
pixy_init addrLast=4 mode=1
pixy_setdefaultturn 0
main_repeat:
  pixy_updatelinemainfeatures
  if pixy_islinevector:
    x0 = pixy_getlinevectorattr(10); x1 = pixy_getlinevectorattr(12)
    error = ((x0 + x1)/2) - center_x
    leftWheel  = speed - Kp*error
    rightWheel = speed + Kp*error
    outservo(L, leftWheel); outservo(R, rightWheel)
  if pixy_getlinebarcode == 6: pixy_setnextturn(-90)
  if pixy_getlinebarcode == 5: pixy_setnextturn(90)
```
