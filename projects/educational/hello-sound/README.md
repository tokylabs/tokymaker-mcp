# Hello Sound
**Topic:** educational-basics · **Complexity:** beginner · **Source:** mini-projects-to-start · **Files:** 1

## Objective
Minimal beginner program — play a steady tone on the buzzer. The canonical 'make a sound / beep' starting point.

## Hardware required
Buzzer / speaker on OUT1 (pin 23).

## What it teaches
`playtone(pin=23, Frequency=500)` writes a square wave and is **non-blocking** — it returns immediately and the tone holds until the next `playtone`/`muteout`. The `delayms(15)` just throttles the loop.

## Key blocks used
`main_repeat`, `playtone`, `delayms`, `math_number`

## Files in this family
| File | Blocks | Complexity |
|------|--------|------------|
| `xml/hello-sound.xml` | 5 | beginner |

## MCP relevance
Canonical clone-and-adapt target for this single concept. Extracted from the
community `mini-projects-to-start` sampler, enabled and made standalone.
Hardware-validated: clean validate, 3892-byte cloud patch, flashes on a
real Tokymaker.

### Adapting it
Change `Frequency` (Hz) for pitch; add `muteout` + a longer delay to make discrete beeps instead of a continuous tone.
