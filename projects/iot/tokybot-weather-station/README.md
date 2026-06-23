# Tokybot Weather Station
**Topic:** iot · **Secondary:** sensors · **Complexity:** advanced · **Author(s):** root · **Files:** 3

## Objective
A three-file weather-station family. The smallest (`tokybot_iot_weather_station.xml`, 75 blocks) is a multi-channel sensor uploader (`luz`, `temp`, `light` feeds). The two larger variants (`iot_toky_weather.xml`, 185 blocks; `iot_toky_weather_norain.xml`, 269 blocks) build a full character "Tokybot" with weather-reactive animations, touch UI, ultrasonic for distance-to-user, and matrix faces — driven by a single `weather` feed.

## Hardware required
- Wi-Fi Tokymaker
- 5 analog inputs (temp/humidity/light/door/etc. via `read_input`)
- Ultrasonic on sonar port
- Buzzer (`playnote`, `muteout` melodies)
- NeoPixel strip (animated weather indicator)
- OLED with `screen_drawcircle` (sun graphic)
- 3 touchpads (`istouchclicked`) for UI navigation
- 1 servo (Tokybot animation)

## Adafruit IO feeds used
| File | Feed(s) | Direction |
|---|---|---|
| `tokybot_iot_weather_station.xml` | `<aio_user>/f/luz`, `<aio_user>/f/temp`, `<aio_user>/f/light` | publish (×3) |
| `iot_toky_weather.xml` | `<aio_user>/f/weather` | subscribe ×2 |
| `iot_toky_weather_norain.xml` | `<aio_user>/f/weather` | subscribe ×3 |

SSID `<REDACTED_SSID>` / `<REDACTED_SSID>`, user `Toky`.

## Key blocks used
`wifi_set`, `iotplatform_login`, `iotplatform_publish`, `iotplatform_getdata`, `iot_isconnected`, `read_input`, `ultrasonic_read`, `istouchclicked`, `outservo`, `playnote`, `muteout`, `setserialrgb`, `clrserialrgb`, `matrix_set_all`, `matrix_get`, `screen_drawcircle`, `screen_setcursor`, `print_screen`, `clear_screen`, `update_screen`, `controls_repeat_ext`, `repeat_counter`, `timer_every`, `random` (×5).

## Files in this family
| file | blocks | notes |
|---|---|---|
| `xml/tokybot_iot_weather_station.xml` | 75 | publisher — 3 separate feeds, sun graphic on OLED, ultrasonic distance. |
| `xml/iot_toky_weather.xml` | 185 | subscriber — single `weather` feed drives matrix faces + sound. |
| `xml/iot_toky_weather_norain.xml` | 269 | extended subscriber variant — adds rain/no-rain animation branches and louder UX (40 `variables_set`, 34 booleans). |

## MCP relevance
- **Publisher + subscriber halves in one family** — model design for splitting "sensor node" from "display node".
- Demonstrates multi-feed publish (`luz`/`temp`/`light`) — pattern for a logger with several measurements.
- The subscriber variants show **single-feed-with-state-codes**: one `weather` Number drives ~10 distinct animations through a `controls_if` ladder (cf. iot-cortana, same idiom).
- Touchpad + ultrasonic combo gives a rich local UX even when offline.

See `DEEP.md` for the full walkthrough.

## Snippet (≤30 lines)
```xml
<block type="timer_every">
  <field name="period">10</field><field name="period_unit">1000</field>
  <statement name="DO">
    <block type="iotplatform_publish">
      <field name="feed">temp</field>
      <value name="data"><block type="read_input"><field name="input_number">34</field></block></value>
      <next><block type="iotplatform_publish">
        <field name="feed">light</field>
        <value name="data"><block type="read_input"><field name="input_number">33</field></block></value>
      </block></next>
    </block>
  </statement>
</block>
```
