# IoT Coffee Machine
**Topic:** iot · **Secondary:** — · **Complexity:** complex (advanced variant) · **Author(s):** tracy, root · **Files:** 2

## Objective
A cloud-controlled Gaggia-style espresso machine. The small `iot-coffee.xml` is the educational starter; `coffee_v9.xml` (tracy, 2 264 blocks) is a near-production firmware with melodies, button menus, multi-page OLED UI, and three Adafruit feeds for telemetry + remote command.

## Hardware required
- Wi-Fi Tokymaker
- Buttons A/B + 3 capacitive touchpads (UI navigation)
- Buzzer for confirmation/alarm tones
- NeoPixel strip(s) — state/heat indicators
- OLED 128×64 — multi-page menu (huge use of `screen_setcursor` and `screen_drawcircle`/`screen_drawline`/`screen_fillcircle`/`screen_drawPixel`)
- Ultrasonic (water-tank level)
- 1 motor output (heating element / pump driver via `output`)
- Local `read_input` (temperature probe)

## Adafruit IO feeds used
- `<aio_user>/f/gaggia.error` — publish, Number (error code)
- `<aio_user>/f/gaggia.input` — subscribe/publish, Number (remote command)
- `<aio_user>/f/gaggia.temp`  — publish, Number (boiler temperature)
- starter variant uses `<aio_user>/f/test.coffee` — publish, Number (placeholder).

## Key blocks used
`wifi_set`, `iotplatform_login`, `iotplatform_publish`, `iot_isconnected`, `isbuttonclicked`, `istouchclicked`/`istouchpressing`, `ultrasonic_read`, `read_input`, `output`, `playnote`, `muteout`, `setserialrgb`, `clrserialrgb`, full OLED set (`screen_setcursor`, `screen_settextsize`, `screen_drawline`, `screen_drawcircle`, `screen_fillcircle`, `screen_drawPixel`, `screen_draw_matrix8`, `print_screen`, `screen_println`, `clear_screen`, `update_screen`), `static_array_get`/`static_array_set` (state machine + 16-slot history buffers).

## Files in this family
| file | blocks | notes |
|---|---|---|
| `xml/iot-coffee.xml` | 74 | starter — single publish feed `test.coffee`, beeps + status display. |
| `xml/coffee_v9.xml` | 2 264 | hero artifact — multi-page UI, melodies, 3 Adafruit feeds, arrays-based menu state. |

## MCP relevance
- Demonstrates the **biggest** Tokymaker IoT program in the corpus — useful as the upper-bound complexity sample for prompt-engineering token budgets.
- Heavy use of `static_array_get/set` to implement menu state and rolling temperature buffers — pattern for multi-page UIs.
- The starter variant `iot-coffee.xml` is the canonical "publish-with-button-trigger" minimal example; pair with `iot-tim` for the simplest possible IoT lesson.

See `DEEP.md` for the full block-by-block walkthrough.

## Snippet (≤30 lines)
```xml
<block type="timer_every">
  <field name="period">5</field><field name="period_unit">1000</field>
  <statement name="DO">
    <block type="iotplatform_publish">
      <field name="feed">gaggia.temp</field>
      <value name="data">
        <block type="read_input"><field name="input_number">34</field></block>
      </value>
    </block>
  </statement>
</block>
```
