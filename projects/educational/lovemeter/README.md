# lovemeter
**Topic:** educational-basics · **Secondary:** sensors · **Complexity:** basic · **Author(s):** root · **Files:** 1

## Concept taught
Read two analog inputs (one per "person"), combine them into a score, and visualize the result as both a slanted line on the OLED and a red intensity on the on-head NeoPixel.

## Hardware required
- 2 analog inputs (IN1, IN3) — typically skin-contact electrodes
- OLED 128×64
- On-head NeoPixel (pin 18)

## Key blocks used
`math_mapinput`, `math_map`, `clear_screen`, `screen_setcursor`, `screen_drawline`, `update_screen`, `setserialrgb`, `delayms`

## Files in this family
| File | Author | Complexity | Notes |
|---|---|---|---|
| `xml/lovemeter.xml` | root | basic | 27 blocks |

## What an LLM should learn from this
- **Map-input-then-combine pattern**: each input is read with `math_mapinput(INx, 0, 200)` to put both on a known scale, then multiplied to get a 0..40000 score (the program reuses the 0..500 sub-range for display).
- **`math_map` as multi-channel display driver**: one source variable `Matching` is remapped via `math_map` separately to (a) screen Y `0..500 → 64..0`, (b) NeoPixel red `0..500 → 0..100`. Same idiom: re-map per output range.
- **Two-point line as gauge**: `screen_setcursor(0, mapY)` then `screen_drawline(128, mapY)` draws a full-width horizontal line whose Y is the gauge level — simpler than a filled bar.

## Snippet
```
main_repeat:
  LovePerson1 = math_mapinput(IN1, 0, 200)
  LovePerson2 = math_mapinput(IN3, 0, 200)
  Matching = LovePerson1 * LovePerson2
  clear_screen
  screen_setcursor(0, map(Matching, 0..500, 64..0))
  screen_drawline(128, map(Matching, 0..500, 64..0))
  update_screen
  setserialrgb(pin=18, red=map(Matching, 0..500, 0..100), 0, 0, index=x)
  delay 100ms
```
