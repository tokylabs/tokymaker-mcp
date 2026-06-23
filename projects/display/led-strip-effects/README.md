# LED Strip Effects
**Topic:** display-strip-led · **Secondary:** art-decoration · **Complexity:** advanced · **Author(s):** root, tracy · **Files:** 7

## Objective
A collection of NeoPixel strip animation patterns: rainbow sweeps, flowing waves, clap-triggered color steps, character-themed palettes (Iron Man), pink-purple gradients, and an audio-driven equalizer. Together they cover the canonical NeoPixel idioms on the Tokymaker.

## Hardware required
- NeoPixel strip on a Tokymaker OUT pin (configured as serial RGB).
- OLED 128x64 I2C @ 0x3D — only used by `lightining5` and `equalizer` for UI text.
- Sound-frequency input (built-in microphone analog channel) — `equalizer`, `Iron man` (clap), `Plotter_clap_Led`-style logic.
- Buttons / analog input — selector UI in `lightining5`.

## Key blocks used
- `setserialrgb(LED, R, G, B)` — write one LED into the buffer.
- `clrserialrgb` — clear the entire buffer to 0,0,0.
- `updateserialrgb` — flush buffer to the strip. **Once called, the driver is in sticky-update mode**: every later `setserialrgb` requires a fresh `updateserialrgb` before it appears on the strip.
- `read_input(sound_freq)` / `read_input(analog)` — drives clap detection and equalizer level.
- `static_array_get`/`static_array_set` — used by `lightining5` to hold palette / pattern tables.
- `screen_*` + `print_screen` / `update_screen` — `lightining5` UI menu.
- `isbuttonclicked` — UI navigation.

## Files in this family
| File | Blocks | Author | Complexity | Pattern |
|------|--------|--------|------------|---------|
| `xml/lightining5.xml` | 249 | tracy | advanced | Menu-driven multi-effect player with static_array palettes |
| `xml/light-effect-strip.xml` | 81 | root | intermediate | Flowing rainbow strip walk |
| `xml/iron-man.xml` | 79 | root | intermediate | Iron-Man red/gold palette, clap-stepped |
| `xml/led-color-effect.xml` | 74 | root | intermediate | Color-stepping cycle |
| `xml/flowing+rainbow+led.xml` | 60 | root | intermediate | HSV rainbow sweep |
| `xml/equalizer.xml` | 41 | root | intermediate | Sound-level bar graph on the strip |
| `xml/perfect_pink_young.xml` | 37 | root | intermediate | Static pink-purple gradient |

## MCP relevance
Reference patterns:
- **HSV rainbow sweep** (`flowing+rainbow+led`): increment a hue offset per frame; for each LED, hue = (offset + i * step) mod 360, convert to RGB, write, flush.
- **Clap-triggered step** (`iron-man`): when `read_input(sound_freq)` exceeds a threshold, advance a state counter that swaps between two palette banks.
- **Sound equalizer** (`equalizer`): map analog sound level to N LEDs lit from the strip's start; remainder cleared with `clrserialrgb`.
- **Menu-driven effect player** (`lightining5`): use OLED + buttons to select among effect functions and tunable parameters (speed, brightness).
- **Static palette via static_array** (`lightining5`): store R, G, B triplets in three parallel static arrays indexed by LED position.

## Snippet (rainbow walk, concept)
```
every frame:
  hue_offset = (hue_offset + speed) mod 360
  for i in 0..N-1:
    hue = (hue_offset + i * spread) mod 360
    (r,g,b) = hsv_to_rgb(hue, 255, brightness)
    setserialrgb(i, r, g, b)
  updateserialrgb()
```

See `DEEP.md` for the sticky-update gotcha, clap-trigger debouncing, and the static_array palette pattern.
