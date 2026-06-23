# Extreme Agility

**Topic:** games · **Secondary:** — · **Complexity:** intermediate · **Author(s):** root · **Files:** 1

## Objective
Two-player reflex game: each player taps their own touchpad as fast as possible to charge their colour on the on-head NeoPixel. Touchpad TP1 (pin 12) charges blue and drains red; TP3 (pin 13) charges red and drains blue. First colour past 90 wins — the OLED prints `BLUE WINS!` or `RED WINS!`.

## Hardware required
- Touchpads TP1 (pin 12), TP3 (pin 13) — `istouchclicked`
- On-head NeoPixel (pin 18, single LED) — `setserialrgb`
- OLED 128x64 — `print_screen`, `clear_screen`, `update_screen`

## Key blocks used
- `variables_set` / `math_change` — `Red` and `Blue` score variables, incremented/decremented with `math_change` on each click
- `istouchclicked` — edge-triggered tap detector for TP1 / TP3
- `setserialrgb` with `pin=18`, `index=1` — drives the on-head LED with the current Red/Blue mix
- `controls_if` + `logic_compare` (`>` 90) — win condition
- `print_screen` / `clear_screen` / `update_screen` — banner messages

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/extreme-agility-game4.xml` | 37 | Minimal two-button reaction game with NeoPixel feedback |

## MCP relevance
- Canonical **"variable as a score, NeoPixel as a meter"** pattern — colour channel value is the player's progress bar.
- Demonstrates the simplest **two-player input scheme** using the built-in touchpads (no extra hardware).
- Shows the **antagonistic counter** trick: every click that adds to one player subtracts from the other, so both players race the same axis.
- Tiny enough to be a good "minimum viable game" reference.

## Snippet
```
# setup: Blue = 0, Red = 0, print "GO!", update
main_repeat:
  if isTouchPadClicked(TP1):    Blue += -4; Red  += 5
  if isTouchPadClicked(TP3):    Red  += -4; Blue += 5
  serialRgbSet(pin=18, index=1, r=Red, g=0, b=Blue)
  if Blue > 90: clear; print "BLUE WINS!"; update
  if Red  > 90: clear; print "RED WINS!";  update
```
