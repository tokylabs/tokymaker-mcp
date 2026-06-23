# Song — Star Wars
**Topic:** audio-music · **Secondary:** — · **Complexity:** intermediate · **Author(s):** tracy · **Files:** 1

## Objective
Plays the opening bars of the Star Wars main theme on the buzzer as a linear, hand-written sequence of `playnote` + `delayms` pairs inside `main_repeat`.

## Hardware required
- Buzzer on OUT pin **23** (every `playnote` targets `output_number=23`).
- Nothing else; no inputs are read.

## Key blocks used
`main_repeat`, `playnote`, `delayms`, `math_number`.

## Files in this family
| File | Role | Blocks | Complexity |
| --- | --- | --- | --- |
| `xml/songstarwars.xml` | 19 hard-coded notes, each a `playnote` followed by a `delayms`. Tempo is encoded in the delay (500 ms = quarter, 1500 ms = dotted). | 58 | intermediate |

## MCP relevance
Minimal "song = linear note list" example, useful as a template for hard-coded melodies. Note numbering matches the chromatic 0..11 convention (C..B). No `muteout` is used — `playnote` plays for its built-in duration; the explicit `delayms` between calls acts as the inter-note rest / sustain.

## Snippet
```text
main_repeat:
  playnote(23, octave=5, note=2);  delayms(500)   # D5
  playnote(23, 5, 2);              delayms(500)   # D5
  playnote(23, 5, 2);              delayms(500)   # D5
  playnote(23, 5, 7);              delayms(1500)  # G5 (dotted)
  playnote(23, 6, 2);              delayms(1500)  # D6 (dotted)
  playnote(23, 6, 0);              delayms(500)   # C6
  playnote(23, 5, 11);             delayms(500)   # B5
  playnote(23, 5, 9);              delayms(500)   # A5
  playnote(23, 6, 7);              delayms(1500)  # G6 (dotted)
  ...
```
