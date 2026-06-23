# Music Box
**Topic:** audio-music · **Secondary:** display-strip-led · **Complexity:** advanced · **Author(s):** root · **Files:** 1

## Objective
Interactive 7-note "music box": each of seven analog inputs plays a note of the C-major scale on the buzzer while the program prints labels, animates a NeoPixel strip, and ramps R/G/B values for visual feedback.

## Hardware required
- Buzzer on OUT pin **23** (`playnote` octave 4, notes 0/2/4/5/7/9/11 — C major).
- 7 analog inputs read by `read_input` (potentiometers, touch pads, photoresistors, etc.).
- NeoPixel strip via `setserialrgb` (3 calls — RGB channel animation).
- OLED screen for note name / value display.

## Key blocks used
`main_repeat`, `read_input`, `logic_compare`, `logic_operation`, `controls_if`, `playnote`, `muteout`, `setserialrgb`, `clear_screen`, `print_screen`, `text`, `text_join_str_num`, `update_screen`.

## Files in this family
| File | Role | Blocks | Complexity |
| --- | --- | --- | --- |
| `xml/music-box-11.xml` | Single-program music box; checks each input, plays the mapped note, updates RGB ramp variables (`redup`, `greenup`, `blueup`) and OLED. | 143 | advanced |

## MCP relevance
Canonical "one input → one note" instrument pattern. Notes are emitted via `playnote(out, octave=4, note=N)` (Tokymaker's chromatic numbering 0..11 = C..B). The program never uses an array — each of 7 inputs is a separate `controls_if`. The `muteout(23)` call after the conditional chain releases the buzzer; remember it triggers the **firmware tone-0 bug** documented in `block-dictionary.md`.

## Snippet
```text
main_repeat:
  I = read_input(IN1)
  O = read_input(IN2)
  L = read_input(IN3)
  ...
  if I > 60: playnote(23, octave=4, note=0)   # C4
  elif O > 60: playnote(23, octave=4, note=2) # D4
  elif L > 60: playnote(23, octave=4, note=4) # E4
  elif ...:    playnote(23, 4, 5)             # F4
  elif ...:    playnote(23, 4, 7)             # G4
  elif ...:    playnote(23, 4, 9)             # A4
  elif ...:    playnote(23, 4, 11)            # B4
  else:        muteout(23)                    # tone-0 bug

  setserialrgb(strip, idx=L, R=red, G=green, B=blue)
  print_screen(text_join_str_num("Note:", value))
  update_screen()
```
