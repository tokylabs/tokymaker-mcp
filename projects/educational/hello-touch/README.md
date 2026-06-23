# Hello Touch
**Topic:** educational-basics · **Complexity:** beginner · **Source:** mini-projects-to-start · **Files:** 1

## Objective
Minimal beginner program — three touchpads set the on-head LED to red / green / blue. The canonical 'react to touch input' starting point. Works on a bare board.

## Hardware required
None — uses the built-in touchpads (TP1/TP2/TP3 = pins 12/14/13) and on-head NeoPixel (pin 18).

## What it teaches
`istouchclicked(pin)` is **edge-triggered** — it fires exactly once per press (use `istouchpressing` for hold-to-repeat). Three independent `controls_if` arms, one per pad, each writing a fresh head colour with `setserialrgb`.

## Key blocks used
`main_repeat`, `controls_if`, `istouchclicked`, `setserialrgb`, `math_number`

## Files in this family
| File | Blocks | Complexity |
|------|--------|------------|
| `xml/hello-touch.xml` | 22 | beginner |

## MCP relevance
Canonical clone-and-adapt target for this single concept. Extracted from the
community `mini-projects-to-start` sampler, enabled and made standalone.
Hardware-validated: clean validate, 3996-byte cloud patch, flashes on a
real Tokymaker.

### Adapting it
Map pads to different colours or actions; use one pad to toggle; swap `istouchclicked` for `istouchpressing` to act while held.
