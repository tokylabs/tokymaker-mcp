# Ottoky Eyes
**Topic:** display-matrix-led · **Complexity:** complex · **Author(s):** face, root, tracy · **Files:** 3

## Objective
Animated eyes / face for the Ottoky robot head, drawn on the OLED 128x64. Two eyes are rendered as circles with pupils that track, blink (eyelid sweep), and react to camera / sensor input. The largest variant (`eyes_aftercam`) couples the eyes to a Pixy camera and to servos.

## Hardware required
- OLED 128x64 I2C @ 0x3D — primary display.
- Pixy camera (vision module) — `eyes_aftercam` uses `pixy_*` blocks for object detection and lamp/LED control.
- Servo(s) on motor shield — `eyes_aftercam` outputs `outservo` for head/eyelid motion.
- Built-in `read_input` (analog) — used by `parpado` ("eyelid") for manual control.

## Key blocks used
- OLED draw: `screen_drawcircle`, `screen_fillcircle`, `screen_drawPixel`, `screen_drawline`, `screen_println`, `screen_setcursor`, `screen_settextsize`, `clear_screen`, `print_screen`, `update_screen`.
- Vision: `pixy_init`, `pixy_updateblocks`, `pixy_ishasblockkind`, `pixy_getblockattr`, `pixy_setlamp`, `pixy_setled`.
- Motion: `outservo`, `dotdrv_init` (motor shield init).
- Input: `read_input`.

## Files in this family
| File | Blocks | Author | Notes |
|------|--------|--------|-------|
| `xml/eyes_aftercam.xml` | 687 | tracy | Full face: eyes + camera tracking + servo |
| `xml/face-5.xml` | 165 | face | Standalone animated face |
| `xml/parpado.xml` | 46 | root | "Eyelid" — single eye opening/closing demo |

## MCP relevance
Shows the **double-buffer OLED pattern**: build the entire frame with `clear_screen` + circles/lines/pixels into the pixel buffer, then `print_screen` + `update_screen` to flush once. Each eye is composed of `screen_fillcircle` (sclera) + `screen_fillcircle` (pupil) — pupil position is the animation parameter. Blinking is a sweep of `screen_drawline` or `screen_fillrect` covering the eye top-down then back up.

`eyes_aftercam` is the integration case: Pixy detects a block, the program reads its centroid, maps it to pupil offset, and the servo turns the whole head toward the object. The OLED eye is the visual feedback channel.

## Snippet (concept)
```
clear_screen
for each eye:
  screen_fillcircle(cx, cy, sclera_r, white)
  screen_fillcircle(cx + pupil_dx, cy + pupil_dy, pupil_r, black)
print_screen
update_screen
```

See `DEEP.md` for blink choreography, Pixy integration, the print_screen/update_screen double-buffer pattern, and authoring a new emote.
