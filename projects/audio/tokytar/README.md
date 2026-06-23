# Tokytar
**Topic:** audio-music · **Secondary:** display-strip-led · **Complexity:** basic→intermediate · **Author(s):** root · **Files:** 3

## Objective
Family of three Tokytar variants — a touch/analog "guitar" that maps an analog input to a buzzer frequency via `math_mapinput` and lights NeoPixels for visual feedback. Includes a full version, a workshop step-by-step, and a stripped merchandising demo.

## Hardware required
- Buzzer on OUT pin **23** (`playtone`).
- Analog input (potentiometer / slider) on an IN pin → mapped to Hz via `math_mapinput`.
- Touch input (`istouchpressing`, in workshop / merchandising variants) to gate the tone.
- NeoPixel strip via `setserialrgb` / `clrserialrgb`.
- OLED screen for labels.

## Key blocks used
`main_repeat`, `read_input`, `math_mapinput`, `playtone`, `output`, `istouchpressing`, `setserialrgb`, `clrserialrgb`, `print_screen`, `screen_println`, `screen_setcursor`, `screen_settextsize`, `update_screen`, `controls_if`, `controls_repeat_ext`, `repeat_counter`, `logic_compare`, `logic_operation`.

## Files in this family
| File | Role | Blocks | Complexity |
| --- | --- | --- | --- |
| `xml/tokytar.xml` | Full instrument: analog slider → Hz mapping, multiple touch zones, RGB feedback, OLED labels. | 89 | intermediate |
| `xml/tokytar_workshop.xml` | Stripped-down classroom build using a `controls_repeat_ext` loop to chase NeoPixel colours while one touch pad gates `playtone`. | 35 | intermediate |
| `xml/tokytar_merchandising.xml` | Minimal demo loop: touch → tone + NeoPixel sweep. Contains an unused `IOT_connected` variable left over from a copy. | 29 | basic |

## MCP relevance
Demonstrates the `math_mapinput(value, in_min, in_max, out_min, out_max)` idiom for turning a 0..1023 analog reading into a useful audio frequency band. Uses `playtone` (Hz) rather than `playnote` (musical pitch), making it a good template for "theremin-like" continuous-pitch instruments. Tone release is implicit — when the touch condition becomes false no `playtone` is issued and the buzzer naturally falls silent on the next loop tick. None of the three variants call `muteout`.

## Snippet (workshop variant)
```text
main_repeat:
  for led in 0..N:
      setserialrgb(strip, led, R, G, B)
  if istouchpressing(pin):
      v = read_input(slider)
      Hz = math_mapinput(v, 0, 1023, 200, 2000)
      playtone(23, Hz)
  # else: no explicit muteout — pin returns to idle
```
