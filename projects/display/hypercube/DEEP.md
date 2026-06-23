# Hypercube — Deep Dive

## 1. Overview
`hypercube.xml` is a 301-block, single-author NeoPixel animation that drives a physical "hypercube" sculpture (a 3D-printed wireframe whose edges are lined with WS2812 LEDs). The program treats the strip as a 1D LED array and synthesises color by summing three phase-shifted sine generators per pixel, modulated by a global intensity. The result is a smooth, slowly-evolving "breathing rainbow" effect with no external input.

## 2. Visual model
- 1D NeoPixel array of length `total_leds`.
- Per-LED color = f(index, time, three independent phases).
- Three sin generators (`light_sin_a`, `light_sin_b`, `light_sin_c`) loosely mapped to R, G, B with offsets controlled by `gap` (spatial frequency) and `speed` (temporal frequency).
- A global `intensity` variable globally dims the whole sculpture (useful for "wake up" / "go to sleep" transitions).
- A `flag` variable gates phase changes; a `counter` advances at a slower cadence than `clock` to step between palette regimes.

## 3. Architecture
Two cadences run in parallel inside `main_repeat`:
- A fast loop iterates the strip, computes per-LED color from the current phase state, and writes it via `setserialrgb`. After the strip is written, `updateserialrgb` is called once to flush.
- A `timer_every 1 ms` advances `clock` by `speed`; conditional branches advance `counter` and toggle `flag` when `clock` crosses thresholds. This drives the slow evolution of the palette.

Render order each frame:
1. Optionally `clrserialrgb` (not always — many frames just overwrite every LED).
2. For each LED index `i` in `0..total_leds-1`: compute three sine values shifted by `i*gap`, scale by `amplitude` and `intensity global`, call `setserialrgb(i, r, g, b)`.
3. `updateserialrgb` — single flush to hardware.

## 4. Block-by-block walkthrough
- `procedures_defnoreturn name="clock"` — function that advances `clock` and `counter` on a 1 ms `timer_every`. This is the animation's heartbeat.
- `math_change clock by speed` — speed = animation rate. Increase for faster sweeps.
- Conditional `if clock > threshold` — wraps phase or flips `flag` to change behaviour regime.
- Main render loop: `controls_repeat_ext` over `total_leds`, with `math_single SIN` of `(clock + i*gap + phase_offset)`. The sin output is in [-1,1]; it is biased and scaled by `amplitude` and `intensity global` to fit 0..255.
- `setserialrgb(index, r, g, b)` — writes one LED into the strip buffer.
- `updateserialrgb` after the loop — flushes.

## 5. Hardware wiring
- One NeoPixel strip on a Tokymaker OUT pin (the block does not select pin in code — the OUT used is the one the strip is plugged into; the Tokymaker firmware routes `setserialrgb` to the configured strip OUT).
- 5 V + GND from the Tokymaker board, with the standard NeoPixel data-line resistor and large bulk capacitor recommended for runs > ~30 LEDs.
- `total_leds` must match the physical strand length. Exceeding the physical length is harmless (extra writes ignored); writing fewer than the physical length leaves trailing LEDs at their last value.

## 6. Patterns demonstrated
- **Phase-shifted multi-sin synthesis** — three sins with different phases drive R, G, B independently, producing a colour-cycling effect that never repeats exactly within human perception time.
- **Spatial frequency via `gap`** — multiplying `i * gap` inside the sin makes the wave move *along* the strip; `speed` makes it move *in time*. Together they yield a travelling wave.
- **Global dimmer via `intensity global`** — multiplied into every channel, allowing fade-in/fade-out without touching the synthesis maths.
- **Decoupled cadences** — `timer_every 1 ms` for state, free-running main loop for rendering. The state is intentionally undersampled relative to the render rate, which is fine because the sin is continuous.
- **Buffer-then-flush** — every LED is written into the buffer first; `updateserialrgb` runs once per frame. This is the correct pattern; calling `updateserialrgb` mid-loop would cause tearing and slow the frame rate dramatically.

## 7. Gotchas
- **`updateserialrgb` stickiness**: once you have called `updateserialrgb` even once, the strip driver remembers that mode. Any subsequent `setserialrgb` will *not* show on the strip until the next `updateserialrgb`. Forgetting this gives the impression that `setserialrgb` "broke".
- **No `clrserialrgb` between frames**: this program intentionally overwrites every LED every frame, so clearing is unnecessary and would only waste cycles. Add `clrserialrgb` only if some LEDs are conditionally skipped in a frame.
- **Sin output range**: `math_single SIN` returns in [-1, 1]. You must bias (+1)/2 and scale to 0..255 — half the code is this scaling.
- **`speed` × 1 ms timer**: if `speed` becomes very large, `clock` overflows the integer range quickly; clamp or wrap explicitly.
- **No pin selection block**: the strip OUT pin is implicit. If two strips are plugged in, only the configured-as-NeoPixel OUT will animate.

## 8. MCP authoring guidance
To adapt:
- **New colour palette**: change the three sin phases (add a constant inside each sin) and/or remap which sin drives which channel. Three sins offset by 120° gives a balanced rainbow; offset by 60° gives a pastel/blue-heavy palette.
- **Different geometry**: `gap` controls the wavelength along the strip. For a long thin strip use a small `gap` (wave fills strip); for a short strip use a larger `gap` to keep a visible gradient.
- **Reactive (sound/touch)**: replace the `timer_every` advance of `clock` with a `read_input(sound_freq)`-driven increment to make the animation pulse to sound.
- **More than one strip**: this program targets one strip; multi-strip needs strip selection (per Tokymaker firmware, the active strip is the one wired to the NeoPixel-OUT).

## 9. Variants table
| Variant | Source | Notes |
|---------|--------|-------|
| Original | `xml/hypercube.xml` | Three-sin synthesis, 1 ms timer, single strip. |

## 10. Representative XML snippet
```xml
<block type="setserialrgb">
  <value name="LED"><block type="variables_get"><field name="VAR">counter</field></block></value>
  <value name="R"><block type="math_arithmetic"><field name="OP">MULTIPLY</field>
    <value name="A"><block type="variables_get"><field name="VAR">intensity global</field></block></value>
    <value name="B"><block type="variables_get"><field name="VAR">light_sin_a</field></block></value>
  </block></value>
  <value name="G">…light_sin_b…</value>
  <value name="B">…light_sin_c…</value>
</block>
<!-- after the per-LED loop: -->
<block type="updateserialrgb"/>
```
