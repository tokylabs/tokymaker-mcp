# heart-beat
**Topic:** educational-basics · **Secondary:** sensors, audio-music · **Complexity:** basic · **Author(s):** root · **Files:** 1

## Concept taught
Read an analog sensor, plot it on the OLED as a scrolling pixel trace, and emit a tone when the signal crosses a threshold.

## Hardware required
- Analog sensor on IN1 (heart-rate / pulse sensor)
- OLED 128×64
- Buzzer / speaker on OUT1

## Key blocks used
`read_input`, `screen_setcursor`, `screen_drawPixel`, `update_screen`, `clear_screen`, `playtone`, `muteout`, `controls_if`, `math_change`

## Files in this family
| File | Author | Complexity | Notes |
|---|---|---|---|
| `xml/heart_beat.xml` | root | basic | 25 blocks |

## What an LLM should learn from this
- **Scrolling waveform pattern**: increment an `x` cursor each loop and plot one pixel at `(x, 64 - sensorValue)` — when `x` reaches 128, `clear_screen` and reset `x=0`. This is the canonical OLED "oscilloscope" idiom.
- **Threshold-to-tone pattern**: `if read_input > 46 then playtone(pin, 1000) else muteout(pin)` — simplest way to turn a sensor reading into audible feedback.
- **Y-axis inversion**: `y = 64 - value` because OLED `(0,0)` is top-left, so larger sensor values appear higher on screen.

## Snippet
```
main_repeat:
  v = read_input(IN1)
  if x < 128:
    screen_setcursor(x, 64 - v)
    screen_drawPixel()
    x += 1
  else:
    clear_screen
    x = 0
  update_screen
  if read_input(IN1) > 46:
    playtone(OUT1, 1000Hz)
  else:
    muteout(OUT1)
```
