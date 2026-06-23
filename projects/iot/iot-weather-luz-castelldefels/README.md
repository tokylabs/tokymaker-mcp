# IoT Luz Castelldefels (Domotica)
**Topic:** iot · **Secondary:** display-strip-led · **Complexity:** intermediate · **Author(s):** root (Toky) · **Files:** 1

## Objective
A home-automation ("domotica") demo for Castelldefels: subscribes to and publishes a `Domotica` feed to toggle two servos plus an OLED status between Encendido (on) and Apagado (off).

## Hardware required
- Wi-Fi Tokymaker
- 2 servos (e.g., curtain + light-switch arms)
- OLED

## Adafruit IO feeds used
- `<aio_user>/f/Domotica` — both publish (×2 `iotplatform_publish`) and subscribe (×1 `iotplatform_getdata`). The program acts as a roundtrip controller: publishes its own state and reads back the commanded state.

(SSID `<REDACTED_SSID>`.)

## Key blocks used
`wifi_set`, `iotplatform_login`, `iotplatform_publish` (×2), `iotplatform_getdata`, `outservo` (×2), `controls_if` (×2), OLED `print_screen`/`clear_screen`/`update_screen`, `text` ("Encendido"/"Apagado"), `logic_compare` (EQ).

## Files in this family
| file | blocks | notes |
|---|---|---|
| `xml/iot-luz-castelldefels.xml` | 33 | bilingual ES UI strings. |

## MCP relevance
- Single-feed bidirectional pattern: `iotplatform_publish` to push state, `iotplatform_getdata` to read the commanded state — classic IoT "echo + command" loop.
- Demonstrates equality compare against `100`/`0` for Boolean-on-numeric feeds (Adafruit IO usually sends `0`/`1`; free-form numbers work too).
- Note: missing `iot_isconnected` guard — easy hardening hook for an MCP-authored variant.

## Snippet (≤30 lines)
```xml
<block type="controls_if">
  <value name="IF0">
    <block type="logic_compare"><field name="OP">EQ</field>
      <value name="A"><block type="iotplatform_getdata"><field name="feed">Domotica</field></block></value>
      <value name="B"><block type="math_number"><field name="NUM">100</field></block></value>
    </block>
  </value>
  <statement name="DO0">
    <block type="outservo">
      <field name="output_number">23</field>
      <value name="angle"><block type="math_number"><field name="NUM">110</field></block></value>
      <next><block type="iotplatform_publish">
        <field name="feed">Domotica</field>
        <value name="data"><block type="math_number"><field name="NUM">1</field></block></value>
      </block></next>
    </block>
  </statement>
</block>
```
