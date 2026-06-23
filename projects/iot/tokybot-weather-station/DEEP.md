# Tokybot Weather Station — Deep Dive

## 1. Overview
A three-file weather family covering both halves of an IoT system. `tokybot_iot_weather_station.xml` (75 blocks) is the **publisher**: it reads several analog sensors + an ultrasonic and pushes them to three Adafruit IO feeds (`luz`, `temp`, `light`). The two larger files (`iot_toky_weather.xml` 185 blocks, `iot_toky_weather_norain.xml` 269 blocks) are the **subscriber half** — a Tokybot character whose face animations on the global 8×8 matrix and NeoPixel strip are driven by a single `weather` feed value. This split is excellent material for teaching MCP how to compose multi-device IoT scenes.

## 2. Architecture
Publisher (`tokybot_iot_weather_station.xml`):
- `wifi_set`/`iotplatform_login` in setup.
- A `main_repeat` containing two `timer_every` blocks: one fires every few seconds and `iotplatform_publish`es each sensor on its own feed; the other refreshes the OLED sun graphic (`screen_drawcircle` ×7).
- Six `outservo` calls animate a sun pointer; `math_map` translates temperature 0–100 to angle 0–180.
- `ultrasonic_read` measures proximity (a person nearby triggers a louder display).

Subscriber (`iot_toky_weather.xml` / `_norain.xml`):
- `wifi_set`/`iotplatform_login` in setup.
- Main loop reads `weather` into a `mood` variable, then a long `controls_if` ladder dispatches to ~10 animation routines.
- Each routine is a `controls_repeat_ext` ×8 over the matrix, using `matrix_set_all` to load a face and `matrix_get(row,col)` to mask `setserialrgb`. Touchpads (`istouchclicked` ×3) override.
- `iot_toky_weather_norain.xml` adds branches for rain vs. norain (40 vs. 25 `variables_set`, 34 vs. 21 booleans) — a richer behaviour tree.
- A buzzer with `playnote`/`muteout` (`iot_toky_weather.xml` uses 5 melodic delays) plays per-state jingles.

## 3. Block-by-block walkthrough (subscriber, norain variant)
- 69 `math_number` constants for face-bitmap rows, colour triples, NeoPixel indices.
- 40 `variables_set` initialise per-frame state (frame index, animation phase, etc.).
- 34 `logic_boolean` populate the `matrix_set_all` 8×8 cells.
- 20 `controls_if` plus 15 `logic_compare` form the mood dispatcher.
- 9 `controls_repeat_ext` with 9 `repeat_counter` reads scan the matrix.
- 10 `setserialrgb` + 7 `clrserialrgb` light/clear pixels per row.
- 5 `random` calls add eye-blink jitter.
- 3 `istouchclicked` give the local override.
- 1 `iotplatform_getdata("weather")` (technically used multiple times in expression positions) returns the cached MQTT value.

The 185-block variant is identical in shape but drops the "no rain" branch and reuses the rain animation generically; it adds 2 `iotplatform_getdata` calls (no `iot_isconnected` guard, so it can re-render stale state if Wi-Fi drops — a teachable gotcha).

## 4. Hardware wiring
- IN1..IN5 (GPIO 34/33/32/39/35) → sensors (temperature, light, humidity, etc., scale 0–100).
- SONAR port → ultrasonic (`getHeadDistance`, `setHeadPort(0)`).
- OUT1 (GPIO 23) → servo (sun pointer).
- OUTx → NeoPixel strip (`addSerialRgb(pin, n)`).
- OLED I2C @ 0x3D.
- TP1/TP2/TP3 — UI override.
- Buzzer on some OUTx.

## 5. Adafruit IO topology
| File | Feed | Direction | Datatype | Cadence |
|---|---|---|---|---|
| publisher | `<aio_user>/f/luz` | publish | Number 0–100 | timer_every (sec) |
| publisher | `<aio_user>/f/temp` | publish | Number 0–100 | timer_every |
| publisher | `<aio_user>/f/light` | publish (×2) | Number 0–100 | timer_every |
| subscriber | `<aio_user>/f/weather` | subscribe (×2–3) | Number (mood id) | each loop tick |

## 6. Patterns demonstrated
- **Sensor split**: each measurement gets its own feed instead of packing into one — easier to graph on Adafruit IO and avoids parsing on the device.
- **State-code mood lamp**: one Number drives many animations via `controls_if` ladder + matrix.
- **Async cadence with `timer_every`**: lets the OLED and the publishes run on different periods.
- **Touchpad-as-override**: same dispatcher accepts either `iotplatform_getdata` or `istouchclicked` as the input, so the device degrades gracefully when Wi-Fi is down.
- **Sensor-threshold-trigger**: ultrasonic distance changes which animation plays — local sensor steering on top of cloud command.

## 7. Gotchas
- The publisher variant pushes three feeds — at default cadence (`timer_every` 1 s) it would exceed Adafruit IO's ~30 pubs/min on the free tier. Bump the period to ≥10 s or aggregate.
- The 185-block subscriber lacks an `iot_isconnected` guard around `iotplatform_getdata` — if Wi-Fi is offline the cached value can be 0 / stale, displaying the wrong face indefinitely. The 269-block variant is also missing the guard but recovers via the touchpad override.
- The publisher uses `ultrasonic_read` (`setHeadPort(0)`) — incompatible with any Pixy camera block; flagged here for any MCP-generated extension.
- `playnote`/`muteout` melodies with embedded `delayms` will briefly block MQTT keepalives — fine for sub-second tones.
- `wifi_set` SSID `<REDACTED_SSID>` and SSID `<REDACTED_SSID>` are hard-coded — strip before sharing.

## 8. MCP authoring guidance
- When the user wants a "weather station that talks to the cloud", suggest using both halves: a stripped-down publisher (one or two feeds, `timer_every` ≥10 s) and a separate subscriber file using a state-code feed.
- For new feeds, follow the `<aio_user>/f/<lowercase>` convention; AIO is case-sensitive in URLs but tolerant in feed keys (lowercase recommended).
- Always wrap `iotplatform_publish` and animation actions in `iot_isconnected` guards.
- Keep the matrix-animation dispatcher to ≤10 branches; beyond that, factor into procedures.

## 9. Variants table
| File | Blocks | Role | Feeds |
|---|---|---|---|
| `tokybot_iot_weather_station.xml` | 75 | publisher | `luz`, `temp`, `light` |
| `iot_toky_weather.xml` | 185 | subscriber, baseline | `weather` |
| `iot_toky_weather_norain.xml` | 269 | subscriber, rain/no-rain | `weather` |

## 10. Representative XML snippet
```xml
<block type="main_repeat">
  <statement name="DO">
    <block type="variables_set">
      <field name="VAR">mood</field>
      <value name="VALUE">
        <block type="iotplatform_getdata"><field name="feed">weather</field></block>
      </value>
      <next><block type="controls_if">
        <value name="IF0">
          <block type="logic_compare"><field name="OP">EQ</field>
            <value name="A"><block type="variables_get"><field name="VAR">mood</field></block></value>
            <value name="B"><block type="math_number"><field name="NUM">2</field></block></value>
          </block>
        </value>
        <statement name="DO0">
          <block type="setserialrgb">
            <field name="pin">23</field>
            <value name="red"><block type="math_number"><field name="NUM">0</field></block></value>
            <value name="green"><block type="math_number"><field name="NUM">0</field></block></value>
            <value name="blue"><block type="math_number"><field name="NUM">100</field></block></value>
          </block>
        </statement>
      </block></next>
    </block>
  </statement>
</block>
```
