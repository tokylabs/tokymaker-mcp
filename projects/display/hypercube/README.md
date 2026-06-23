# Hypercube
**Topic:** display-strip-led · **Secondary:** art-decoration · **Complexity:** complex · **Author(s):** root · **Files:** 1

## Objective
Drive a 3D-printed LED "hypercube" sculpture with phase-shifted sinusoidal brightness sweeps across one or more NeoPixel strips, producing a continuously evolving light animation.

## Hardware required
- NeoPixel strip(s) on a Tokymaker OUT pin (strip length up to 256 LEDs per strand).
- No OLED rendering required.
- No 8x8 matrix required.

## Key blocks used
- `clrserialrgb` — clear strip buffer.
- `setserialrgb` — write a single LED's RGB to the buffer.
- `updateserialrgb` — flush buffer to the strip. (Once called, the driver enters sticky update mode: every subsequent `setserialrgb` requires a fresh `updateserialrgb` to be visible.)
- `timer_every` — drives an internal `clock` counter and the `speed` cadence.
- Variables: `light`, `clock`, `amplitude`, `speed`, `intensity global`, `gap`, `total_leds`, `counter`, `light_sin_a/b/c`, `flag`.
- `math_arithmetic`, `math_single` (sin) — phase-shifted brightness curves.

## Files in this family
| File | Blocks | Author | Complexity |
|------|--------|--------|------------|
| `xml/hypercube.xml` | 301 | root | complex |

## MCP relevance
Canonical example of a long, phase-modulated NeoPixel animation: three independent sin generators (`light_sin_a/b/c`) feed per-LED color components, with a global `intensity` scaler. Teaches the buffer-then-flush pattern (`setserialrgb` x N -> `updateserialrgb`) and the use of `timer_every` to decouple animation speed from main loop iteration speed.

## Snippet (concept)
```
every 1 ms: clock += 1 * speed
for i in 0..total_leds:
  r = intensity * (0.5 + 0.5*sin(clock + i*gap))
  g = intensity * (0.5 + 0.5*sin(clock + i*gap + phase_b))
  b = intensity * (0.5 + 0.5*sin(clock + i*gap + phase_c))
  setserialrgb(i, r, g, b)
updateserialrgb()
```

See `DEEP.md` for the full architecture, hardware notes, and authoring guidance.
