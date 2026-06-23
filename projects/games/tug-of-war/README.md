# Tug of War

**Topic:** games · **Secondary:** controllers-gamepad, audio-music · **Complexity:** advanced · **Author(s):** root · **Files:** 2

## Objective
Two-player button-mash. A virtual rope position (`PositionCircleInPrecent0to100`, drawn as a filled circle on a horizontal line on the OLED) is pulled left/right by each side's "win" counter. Each input event plays a short tone via `playnote` then `muteout`. A NeoPixel meter mirrors the rope position. `tugofwar.xml` reads onboard Button A / Button B and TP1; `tugofwarhacked.xml` replaces button input with two `read_input` channels (IN1/IN2) so external arcade buttons or larger props can be wired in.

## Hardware required
- Buttons A=0, B=1 (or IN1/IN2 in the hacked variant) — `isbuttonclicked` / `isbuttonpressing` / `read_input`
- Touchpad TP1 (pin 12) — `istouchclicked` (reset / centre line trigger)
- Buzzer on an OUT pin via `playnote` + `muteout`
- On-head NeoPixel (pin 18) — `setserialrgb`
- OLED 128x64 — primitives, text, fill circle for the "rope ball"

## Key blocks used
- `isbuttonpressing` / `isbuttonclicked` (variant A) or `read_input` thresholded (variant B)
- `math_change` on `PositionCircleInPrecent0to100` — the score axis
- `math_map` — percentage → pixel X for the ball
- `screen_drawline`, `screen_fillcircle`, `screen_setcursor`, `print_screen`, `screen_println`, `screen_settextsize`
- `playnote` + `muteout` — feedback chirps (cf. block dictionary: `muteout` writes `outTone(pin,0)` to work around the tone-0 firmware bug)
- `setserialrgb` (pin 18) — single-pixel meter
- `delayms` — small audio gap between note on / mute

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/tugofwar.xml` | 106 | Original: onboard Button A vs Button B with TP1 |
| `xml/tugofwarhacked.xml` | 135 | "Hacked" variant — IN1/IN2 analog thresholds replace button blocks; adds `IN1C`/`IN2C` calibration vars |

## MCP relevance
- Classic **score-axis-as-pixel-position** pattern with `math_map`.
- Two clean variants showing the **"swap the input layer, keep the game"** refactor: same render code, but inputs change from `isbuttonpressing` to `read_input > threshold`. Good template for adapting any input.
- Shows the **note-then-mute idiom**: `playnote(pin, oct, note); delay(50); muteout(pin);` — required because the firmware tone is sticky and `muteout` is the documented way to silence it.
- Uses NeoPixel `setserialrgb` as a peripheral meter that mirrors the OLED state (no `updateserialrgb`, so auto-flush stays on).

## Snippet
```
# init: v=10, voff=20, von=80, PositionX=64, PositionCircleInPrecent0to100=50
main_repeat:
  clear_screen
  screen_drawline(0,32 -> 128,32)             # the rope
  PositionX = map(PositionCircleInPrecent0to100, 0..100, 0..128)
  screen_setcursor(PositionX, 32); screen_fillcircle(r=4)

  if isButtonPressing(A):  PositionCircleInPrecent0to100 -= 2
                           playnote(OUT, oct=4, C); delay(50); muteout(OUT)
  if isButtonPressing(B):  PositionCircleInPrecent0to100 += 2
                           playnote(OUT, oct=4, G); delay(50); muteout(OUT)
  if isTouchClicked(TP1):  PositionCircleInPrecent0to100 = 50   # reset
  serialRgbSet(pin=18, index=1, r=RedLed, g=0, b=0)             # meter
  update_screen
```
