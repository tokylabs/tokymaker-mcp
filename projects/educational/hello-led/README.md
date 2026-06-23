# Hello LED
**Topic:** educational-basics · **Complexity:** beginner · **Source:** mini-projects-to-start · **Files:** 1

## Objective
Minimal beginner program — blink the on-head NeoPixel red. The canonical 'blink an LED' starting point. Works on a bare board (no external hardware). Validated end-to-end and flashed on real hardware.

## Hardware required
None — uses the built-in on-head NeoPixel (pin 18, index 1).

## What it teaches
`setserialrgb(pin=18, index=1)` to red, a `delayms`, the same block set to 0/0/0 (off), another delay — the on/off/delay loop that is the 'hello world' of LEDs.

## Key blocks used
`main_repeat`, `setserialrgb`, `delayms`, `math_number`

## Files in this family
| File | Blocks | Complexity |
|------|--------|------------|
| `xml/hello-led.xml` | 15 | beginner |

## MCP relevance
Canonical clone-and-adapt target for this single concept. Extracted from the
community `mini-projects-to-start` sampler, enabled and made standalone.
Hardware-validated: clean validate, 3936-byte cloud patch, flashes on a
real Tokymaker.

### Adapting it
Change the RGB numbers for a different colour; change the `delayms` for blink speed; drop the 'off' block for a solid colour.
