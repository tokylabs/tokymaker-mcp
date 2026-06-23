# Plotter — Deep Dive

## 1. Overview
Five "plotter" programs that, despite the name, are mostly **oscilloscope-style time-series renderers** on the OLED 128x64. One variant (`plotter_clap_led`) extends the pattern to drive a digital output, and the family's larger members can in principle drive a physical X-Y pen plotter via motor outputs. The five files share a common scaffold (sample → map → plot → advance column) with variation in input source and persistence behaviour.

## 2. Visual model
- OLED is treated as a 128-column × 64-row scrolling chart.
- A "cursor" column advances by 1 per sample; when it reaches 128, it wraps to 0.
- Two persistence modes:
  - **Wrap-and-clear**: when the cursor wraps, `clear_screen` wipes the canvas. The most recent 128 samples are visible.
  - **Persistent**: never clear — the plot overwrites the oldest pixels in place. The screen shows a tangled history.
- In `plotter-dots`, the trace is individual pixels; in `plotter` and `plotter-micro-2022`, consecutive samples are connected with `screen_drawline` for a continuous curve.

## 3. Architecture
Standard render loop:
```
timer_every period:
  raw = read_input(source)
  y = map(raw, raw_min, raw_max, 63, 0)   # invert so up = high
  if line_mode:
    screen_drawline(col-1, prev_y, col, y, 1)
  else:
    screen_drawPixel(col, y, 1)
  prev_y = y
  col = col + 1
  if col >= 128:
    col = 0
    if wrap_clear: clear_screen
  print_screen; update_screen
```

In `plotter_clap_led`:
```
timer_every period:
  level = read_input(sound_freq)
  y = map(level, 0..max, 63, 0)
  screen_drawPixel(col, y, 1)
  if level > clap_threshold: output(led_pin, 1)
  else: output(led_pin, 0)
  # ... col advance
```

In `plot_acceleration`:
```
timer_every period:
  ax = read_input(accel_x); ay = read_input(accel_y); az = read_input(accel_z)
  magnitude = sqrt(ax² + ay² + az²)   # often just |ax| in this minimal version
  y = map(magnitude, ...)
  plot at col; advance col
```

## 4. Block-by-block summary

### plotter-micro-2022.xml (82 blocks)
Highest-resolution variant. Sampling rate higher (via shorter `timer_every`), uses `screen_drawline` to connect points, includes axis labels via `screen_setcursor` + `screen_settextsize`.

### plotter-dots.xml (57 blocks)
Dot mode. `screen_drawPixel` per sample. Simpler, but the trace looks discrete.

### plotter.xml (56 blocks)
Standard. Likely line mode with default sampling rate.

### plotter_clap_led.xml (46 blocks)
Plots sound level *and* drives a digital `output` pin when sound exceeds threshold. Demonstrates fan-out: one analog source produces both a chart trace and a binary actuator signal.

### plot_acceleration.xml (25 blocks)
Minimal. Reads one accelerometer axis (or magnitude) and plots it. No labels, no decoration. Good "Hello, time-series" example.

## 5. Hardware wiring
- OLED: internal I2C.
- Analog source: a potentiometer on an analog input (for `plotter`, `plotter-dots`, `plotter-micro-2022`); the built-in microphone (`plotter_clap_led`); the internal accelerometer (`plot_acceleration`).
- `output(pin, value)` in `plotter_clap_led` drives the chosen digital pin — wire an LED+resistor (or motor driver) to that pin.
- For a **physical X-Y pen plotter** (implied by the family name), you'd extend `plotter` / `plotter-micro-2022` with two motor outputs that move the pen carriage to the same (x, y) coordinates being drawn on the OLED. None of the included files implement a full physical plotter — they are screen-only.

## 6. Patterns demonstrated
- **Column-cursor time-series plot** — the universal pattern for live charts on small displays.
- **Wrap-and-clear vs persistent** — two valid persistence modes; choose based on whether you want history or just the latest window.
- **`timer_every` for fixed sampling cadence** — decouples sample rate from main-loop rate.
- **`math_map` for axis scaling** — input range → pixel range, often with inverted y so "up" is "high".
- **Line vs dot mode** — `screen_drawline` between consecutive samples gives continuous curves; `screen_drawPixel` gives a discrete scatter.
- **Sensor fan-out** — one input drives both a visualisation and an actuator (`plotter_clap_led`).
- **Buffer-and-flush** every frame — `print_screen` + `update_screen` after the per-sample draw.

## 7. Gotchas
- **`update_screen` per sample vs per frame**: at high sample rates (e.g. 100 Hz), calling `update_screen` every sample overwhelms the I2C bus. Either:
  - Batch updates (flush every N samples), or
  - Lower sample rate to ~30 Hz.
- **`clear_screen` only at wrap** in wrap-mode. Calling it every sample erases your one new pixel.
- **`y` inversion**: forgetting to map "high value → low pixel y" gives an upside-down plot. The standard idiom is `map(raw, 0, max, 63, 0)`.
- **`prev_y` initialisation**: line mode needs a previous y to connect to. Initialise `prev_y = y` on the first sample (or skip drawing the line on iteration 0).
- **`output` pin choice**: `plotter_clap_led` uses a digital output. Picking a pin that is shared with a peripheral (e.g. the OLED I2C lines) will break the display. Use a free OUT.
- **`read_input(sound_freq)` is noisy**: same as in led-strip-effects, use a two-threshold debounce for reliable clap detection.
- **Accelerometer raw range** differs per axis and per device — calibrate `math_map` per axis.

## 8. MCP authoring guidance
- **New source**: swap `read_input(...)` for any input (temperature, light, distance). Update `math_map` to that source's range.
- **Multi-channel plot**: maintain N `prev_y_i` variables; on each sample, plot each at a slightly different colour or row band. The OLED is 1-bit so distinguishing channels needs spatial separation (top half vs bottom half) rather than colour.
- **Physical pen plotter**: add two motor outputs that mirror the screen coordinates; map screen 0..127 / 0..63 to motor steps. The clap-LED variant shows the `output` block pattern; extend with `outservo` or `outmotor` for full motion.
- **Trigger / threshold**: `plotter_clap_led` shows the binary trigger pattern. Generalise to a Schmitt-trigger (two thresholds) for stable behaviour.

## 9. Variants table
| Variant | File | Distinguishing feature |
|---------|------|------------------------|
| Micro plotter | `plotter-micro-2022.xml` | Higher resolution, axis labels |
| Dot plotter | `plotter-dots.xml` | Pixel-per-sample, no line |
| Standard plotter | `plotter.xml` | Line-connected trace |
| Clap-LED plotter | `plotter_clap_led.xml` | Plot + digital output threshold |
| Acceleration plot | `plot_acceleration.xml` | Accelerometer source, minimal |

## 10. Representative XML snippet
```xml
<block type="timer_every">
  <field name="period">50</field>
  <field name="unit">1</field>
  <statement name="DO">
    <block type="variables_set">
      <field name="VAR">y</field>
      <value name="VALUE"><block type="math_map">
        <value name="VALUE"><block type="read_input">…</block></value>
        <!-- map 0..1023 to 63..0 -->
      </block></value>
    </block>
    <next><block type="screen_drawPixel">
      <value name="X"><block type="variables_get"><field name="VAR">col</field></block></value>
      <value name="Y"><block type="variables_get"><field name="VAR">y</field></block></value>
      <value name="COLOR"><block type="math_number"><field name="NUM">1</field></block></value>
    </block></next>
  </statement>
</block>
```
