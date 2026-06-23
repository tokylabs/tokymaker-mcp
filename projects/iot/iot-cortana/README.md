# IoT Cortana
**Topic:** iot · **Secondary:** display-matrix-led · **Complexity:** complex · **Author(s):** root · **Files:** 2

## Objective
A "voice-assistant" themed cloud demo where a remote MQTT command makes a Tokymaker animate an 8×8 NeoPixel matrix face and read back a state, mimicking Cortana's reactive LED display. The starter `iot_cortana.xml` (21 blocks) is the minimal version; `tokycloud_plus_cortana_v1.xml` (380 blocks) is the full animation suite.

## Hardware required
- Wi-Fi Tokymaker
- NeoPixel matrix (≤256 LEDs; uses the global 8×8 matrix via `matrix_set_all` / `matrix_get`)
- Touchpad (`istouchclicked`) for local override
- OLED for status text

## Adafruit IO feeds used
- starter (`iot_cortana.xml`): `<aio_user>/f/test` — both publish (×1) and subscribe (×1), Number (command code).
- hero (`tokycloud_plus_cortana_v1.xml`): `<user>/f/weather` (template SSID/user) — subscribe (×3 `iotplatform_getdata`) + publish (×1). The hero file is a coordinated mood lamp: it reads weather, animates accordingly, then echoes its state.

## Key blocks used
`wifi_set`, `iotplatform_login`, `iotplatform_publish`, `iotplatform_getdata`, `iot_isconnected`, `istouchclicked`, `matrix_set_all` (8×8 grid), `matrix_get`, `setserialrgb`, `clrserialrgb` (heavy use, ×17 in the hero), OLED `print_screen`/`clear_screen`/`update_screen`/`screen_settextsize`, `controls_repeat_ext` (×12), `repeat_counter` (×12) — used to drive the matrix animation row-by-row.

## Files in this family
| file | blocks | notes |
|---|---|---|
| `xml/iot_cortana.xml` | 21 | starter — one feed `test`, single matrix face, single touchpad command. |
| `xml/tokycloud_plus_cortana_v1.xml` | 380 | hero — multi-frame matrix animation reacting to the `weather` feed; 89 `math_number`, 58 booleans, 4 `iotplatform_getdata`. |

## MCP relevance
- Showcases the **`matrix_set_all` + `matrix_get` idiom** for IoT-driven LED art — uncommon but useful when the user wants "remote face".
- Demonstrates the publish-and-subscribe round-trip on a single feed name (`test`) — handy when teaching MQTT "echo" semantics.
- Uses `controls_repeat_ext` with `repeat_counter` to scan the 8×8 matrix — a generalisable pattern for any per-pixel animation.

See `DEEP.md` for the full walkthrough.

## Snippet (≤30 lines)
```xml
<block type="controls_if">
  <value name="IF0">
    <block type="logic_compare"><field name="OP">EQ</field>
      <value name="A"><block type="iotplatform_getdata"><field name="feed">test</field></block></value>
      <value name="B"><block type="math_number"><field name="NUM">1</field></block></value>
    </block>
  </value>
  <statement name="DO0">
    <block type="matrix_set_all"><!-- 8×8 boolean grid: smile face --></block>
  </statement>
</block>
```
