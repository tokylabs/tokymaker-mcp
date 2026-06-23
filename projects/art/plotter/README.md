# Plotter
**Topic:** art-decoration · **Secondary:** sensors · **Complexity:** intermediate · **Author(s):** root · **Files:** 5

## Objective
Five plotter-style programs that visualize input as a trace on the OLED 128x64 (and, in one variant, drive motor outputs for a physical pen plotter). Includes dot-style plotting, micro-plotter (high-resolution), an equalizer trace, a clap-LED plotter, and an acceleration plot.

## Hardware required
- OLED 128x64 I2C @ 0x3D — primary canvas.
- Analog inputs — potentiometers for pen position (`plotter`, `plotter-dots`, `plotter-micro-2022`); microphone for `plotter_clap_led`; accelerometer for `plot_acceleration`.
- Motor outputs (`output` block) — `plotter_clap_led` drives a digital output, and the physical plotter variants drive motor channels.

## Key blocks used
- `screen_drawPixel(x, y, color)` — primary trace primitive (dots-mode).
- `screen_drawline` — segment-mode trace.
- `read_input` — analog source.
- `math_map` / `math_mapinput` — scale input range to screen.
- `clear_screen`, `print_screen`, `update_screen` — buffer management.
- `output` — digital output for motors / LEDs (`plotter_clap_led`).
- `timer_every` — sampling cadence.

## Files in this family
| File | Blocks | Author | Demo |
|------|--------|--------|------|
| `xml/plotter-micro-2022.xml` | 82 | root | High-resolution plotter |
| `xml/plotter-dots.xml` | 57 | root | Dot-style plot |
| `xml/plotter.xml` | 56 | root | Standard line plot |
| `xml/plotter_clap_led.xml` | 46 | root | Clap-triggered LED + plot |
| `xml/plot_acceleration.xml` | 25 | root | Accelerometer time-series |

## MCP relevance
This family is the reference for **scrolling time-series visualization** on the OLED. The canonical pattern:
1. Sample input on `timer_every`.
2. Map to y on the OLED (0..63).
3. Plot at `x = current_column`; increment column.
4. When column reaches 128, wrap to 0 and `clear_screen` (or scroll by redrawing from a circular buffer).

The clap-LED variant adds **digital output triggering**: when `read_input(sound_freq)` exceeds a threshold, an `output` pin is asserted (driving an LED or motor) — same pattern as the led-strip-effects clap detection but with a digital output instead of NeoPixel.

## Snippet (concept — scrolling plot)
```
every 50 ms:
  y = map(read_input(analog), 0..1023, 63..0)  # invert so high = up
  screen_drawPixel(col, y, 1)
  col = col + 1
  if col >= 128: col = 0; clear_screen
  print_screen; update_screen
```

See `DEEP.md` for the column-cursor pattern, persistent vs cleared canvas, motor-output integration for the physical plotter, and the clap-LED gotcha.
