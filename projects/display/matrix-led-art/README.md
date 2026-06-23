# Matrix LED Art
**Topic:** display-matrix-led · **Secondary:** art-decoration · **Complexity:** complex · **Author(s):** Ben, Community codes, root, tracy · **Files:** 13

## Objective
The largest family in this knowledge base — 13 programs that all paint the global 8x8 LED matrix using one of two idioms: per-cell writes via `matrix_set_one`, or sprite playback by reading a pre-authored frame stored in `static_array` and unpacking it into the matrix. Themes cluster into hearts, Christmas/holiday, custom drawings, sensor demos, and image storage.

## Hardware required
- 8x8 LED matrix (the Tokymaker firmware renders the matrix via the OLED — `draw_matrix8` is the bridge; in this family `matrix_set_*` is used directly).
- OLED 128x64 I2C @ 0x3D — used by Ben's and tracy's programs for status/UI.
- On-head NeoPixel (pin 18) and/or NeoPixel strip — used by `tokymodules_lightled8x8_4.2`, `ilovelux`, `matrix_heart` for accent lighting.
- Accelerometer analog input — `acelerometro-matriz` reads tilt to drive matrix patterns.
- Buttons — `tokymodules_lightled8x8_4.2`, `logo`, `matrix_v3_drawings` for UI selection.

## Key blocks used
- `matrix_set_one(x, y, value)` — light one cell of the 8x8.
- `matrix_set_all(value)` — light or clear all 64 cells at once.
- `matrix_get(x, y)` — read a cell (used by sensor / state-machine code).
- `static_array_get`/`static_array_set` — sprite/frame storage as 64-entry arrays.
- `clrserialrgb` / `setserialrgb` / `updateserialrgb` — accent NeoPixel.
- `screen_drawPixel`/`screen_drawline`/`screen_fillcircle`/`screen_println` + `print_screen` + `update_screen` — OLED UI on the larger programs.
- `read_input` — buttons, accelerometer.

## Files in this family
Clustered by theme:

### Sprite playback / drawings (the canonical pattern)
| File | Blocks | Author | Notes |
|------|--------|--------|-------|
| `xml/logo.xml` | 1232 | tracy | Largest in batch — animated logo across many frames |
| `xml/matrix_v3_drawings.xml` | 360 | tracy | Drawing-tool / multi-sprite player (v3) |
| `xml/tokymodules_lightled8x8_4.2.xml` | 188 | Ben | Light-LED module v4.2 with NeoPixel accent |
| `xml/ben_led_matrix_map_test.xml` | 112 | Community codes | Tests Ben's map encoding |
| `xml/matrix-led-image.xml` | 39 | Community codes | Minimal sprite-from-array example |
| `xml/led_test2.xml` | 42 | tracy | Sprite test harness |

### Hearts
| `xml/matrix_heart.xml` | 82 | root | Heart sprite + NeoPixel accent |
| `xml/matrix-screen-heart.xml` | 51 | root | Heart drawn directly to OLED via `screen_*` |

### Text / "I love" decorations
| `xml/ilovelux.xml` | 68 | root | "I love LUX" rolling text via matrix |
| `xml/decoracion-i-love-toky-matrix-led.xml` | 68 | root | "I love Toky" decoration |

### Sensor + matrix
| `xml/acelerometro-matriz.xml` | 83 | root | Accelerometer tilt → matrix pattern |

### Tests / generic
| `xml/matrix.xml` | 89 | root | Generic matrix exercise |
| `xml/matrix_tests.xml` | 50 | root | Per-block matrix smoke tests |

(`Community codes/LED_Test` was dropped as a duplicate.)

## MCP relevance
This family is **the** reference for the canonical 8x8 sprite-table pattern: store an 8x8 frame as a 64-entry `static_array` (or as 8 entries of 8-bit bitmasks), then unpack into the matrix with two nested `controls_repeat_ext` and `matrix_set_one`. The hearts and "I love" variants are minimal teaching examples; tracy's `logo.xml` and `matrix_v3_drawings.xml` show multi-frame animation by indexing into a 2D array of frames.

The family also covers:
- **Direct per-cell drawing** (no array) — `matrix_set_one` called many times with literal coordinates, e.g. `matrix_screen-heart`.
- **OLED-drawn matrix** — `matrix-screen-heart.xml` draws the heart with `screen_drawPixel`/`screen_fillcircle` instead of `matrix_set_one` — useful when you need a non-binary (anti-aliased) image.
- **Sensor-driven matrix** — `acelerometro-matriz` maps tilt to lit cells, demonstrating `read_input` → `math_map` → `matrix_set_one`.

## Snippet (sprite playback, concept)
```
sprite = static_array of 64 ints (0 or 1), authored as an 8x8 image
for y in 0..7:
  for x in 0..7:
    matrix_set_one(x, y, static_array_get(sprite, y*8 + x))
```

See `DEEP.md` for the full sprite-table pattern, multi-frame animation, `matrix_set_all` for clearing, the OLED-renders-the-matrix routing via `draw_matrix8`, and a guide to authoring a new sprite.
