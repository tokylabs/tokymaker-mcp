# Mini Projects to Start
**Topic:** educational-basics · **Secondary:** audio, display, neopixel, servo, touch · **Complexity:** intermediate · **Author(s):** Community codes · **Files:** 1 (9 sub-projects)

## Objective
A beginner sampler the Tokymaker community ships to teach single-concept building blocks. The XML contains **nine independent `main_repeat` snippets, all marked `disabled="true"`**, sitting side-by-side in the workspace canvas. A student enables one at a time, flashes it, learns the concept, then moves on. There are **zero IoT blocks** — this is hardware basics (touchpads, buzzer, NeoPixel strip + on-head LED, servo, OLED, analog input).

> Original location: `projects/iot/tokyiot-demo/xml/mini-projects-to-start-5.xml`. The Phase-3 audit found the file contains no IoT blocks at all; promoted here under the correct topic.

## Hardware required
Different sub-projects need different peripherals — none requires all at once. Across the nine snippets:
- Buzzer / speaker on OUT1 (`playtone` pin 23) — sub-projects #1, #2.
- Rotation sensor on IN1 (`read_input` pin 34) — sub-projects #2, #3, #5, #7.
- NeoPixel strip (8 LEDs) on OUT1 (`setserialrgb` pin 23) — sub-project #3.
- On-head NeoPixel on pin 18 (single pixel, index 1) — sub-projects #4, #8, #9. *(Audit-corrected fact: the on-head built-in left/right LEDs are plain GPIO 4/15; the NeoPixel on pin 18 is the separate addressable one this sampler uses.)*
- Servo with helix on OUT1 (pin 23) — sub-project #5.
- OLED 128×64 (I2C 0x3D) — sub-projects #6, #7.
- Touchpads TP1/TP2/TP3 (`istouchclicked` pins 12/14/13) — sub-projects #8, #9.

## Key blocks used
`main_repeat`, `playtone`, `math_mapinput`, `setserialrgb`, `clrserialrgb`, `outservo`, `print_screen`, `screen_println`, `update_screen`, `clear_screen`, `text_join_str_num`, `read_input`, `istouchclicked`, `controls_if`, `logic_compare`, `math_change`, `variables_get`, `delayms`.

## Files in this family
| file | blocks | notes |
|---|---|---|
| `xml/mini-projects-to-start-5.xml` | 126 (9 disabled sub-projects) | Community-codes sampler. All top-level blocks are `disabled="true"` — enable one at a time. |

## MCP relevance
- **The single best LLM-cloning template for single-concept Tokymaker requests.** Each sub-project teaches one canonical idiom in 5–60 blocks. When a user asks "make a buzzer beep" or "set the on-head LED red on touch", clone the matching snippet and adapt.
- Sub-project quick-pick:
  - User wants "buzzer at fixed pitch" → §1.
  - User wants "buzzer pitch from rotation sensor" → §2.
  - User wants "moving rainbow dot on a NeoPixel strip" → §3.
  - User wants "on-head LED solid colour" → §4.
  - User wants "servo follows rotation knob" → §5.
  - User wants "OLED text + delay + clear" → §6.
  - User wants "OLED shows live sensor value" → §7.
  - User wants "three touchpads pick R/G/B colour" → §8.
  - User wants "press-to-fade-up the colour channels (clamped 0..100)" → §9.

See `DEEP.md` for the per-sub-project block-by-block walkthrough and pattern cross-references.

## Snippet (≤30 lines) — sub-project #4: solid colour on the head NeoPixel
```xml
<block type="main_repeat">
  <statement name="repeat_code">
    <block type="setserialrgb">
      <field name="pin">18</field>
      <value name="red"><block type="math_number"><field name="NUM">100</field></block></value>
      <value name="green"><block type="math_number"><field name="NUM">0</field></block></value>
      <value name="blue"><block type="math_number"><field name="NUM">0</field></block></value>
      <value name="index"><block type="math_number"><field name="NUM">1</field></block></value>
    </block>
  </statement>
</block>
```
