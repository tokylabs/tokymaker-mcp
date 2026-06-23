# TokySnake IoT — Deep Dive

## 1. Overview
Four Community-authored variants of the TokySnake game that add Adafruit-IO MQTT integration. They share the base TokySnake architecture (3-NeoPixel-strip playfield, OLED HUD, analog direction, touch reset, ring-buffer body) and layer in `wifi_set` / `iotplatform_login` / `iotplatform_publish` / `iotplatform_getdata` / `iot_isconnected`. Split from the main `tokysnake` family because IoT introduces a non-trivial new dependency surface (WiFi + MQTT broker + Adafruit account).

What's clever: the IoT path is **purely additive**. The game loop never blocks on IoT; every network side-effect is gated by `iot_isconnected`, so an offline board still plays Snake normally.

## 2. Architecture
```
+------------------------------------------------------------+
| setup (synthesized from wifi_set + iotplatform_login)      |
|   wifiStart -> mqttSetServer -> mqttSetUsr -> mqttStart    |
|   mqttAddSubscribe("snake_cmd")                            |
+------------------------------------------------------------+
| main_repeat (50 ms)                                        |
|   - input (read_input IN1/IN2/IN5, istouchclicked TP1)     |
|   - timer_every #1 (10 ms or 5 ms): snake step             |
|   - timer_every #2 (newer files only): IoT heartbeat       |
|   - timer_every #3 (newer files only): HUD refresh         |
|   - if iot_isconnected:                                    |
|       remote = iotplatform_getdata("snake_cmd")            |
|       if event: iotplatform_publish("snake_score", score)  |
|   - render strips + OLED                                   |
+------------------------------------------------------------+
```

## 3. Block-by-block walkthrough

### Setup
- `wifi_set` — emits nothing in the main flow; its generator pushes `wifiStart("ssid","pass")` into `Blockly.Arduino.setups_`.
- `iotplatform_login` — same: pushes `mqttSetServer`, `mqttSetUsr`, `mqttSetTopic`, `mqttStart` into setup.
- Initial `variables_set` cascade — same as base TokySnake (head, direction, length, score, food).

### Input / direction
Identical to base TokySnake: thresholded `read_input` on IN1=34, IN2=33, and either IN5=39 (most variants) or IN4=39 (in `…_in4_nov02.xml` — the field name `input_number=39` is IN5/IN4 depending on the routing the author wired).

### Game step (inside `timer_every`)
Same advance/collide/grow logic as base. On game-over the program enters an IoT publish branch guarded by `iot_isconnected`.

### IoT block usage (counts per file)
- `wifi_set`: 1
- `iotplatform_login`: 1
- `iotplatform_publish`: 1 (push score)
- `iotplatform_getdata`: 1 (subscribe to remote command)
- `iot_isconnected`: 2 (one gate around publish, one around getdata or HUD indicator)

### Render
Three `clrserialrgb` for the strips (8 in the early file, 11 in newer = the newer files re-clear extra strips for a per-frame HUD pixel). One `setserialrgb` per body cell + one for food + one for the on-head NeoPixel. OLED `print_screen` calls show score and a connection indicator.

## 4. Hardware wiring
- **OUT1=23, OUT2=26, OUT3=25** — NeoPixel strips A/B/C
- **OUT4=5 (`output_number=5`) and pin 27** — game-over actuator (`outservo` + `output`)
- **On-head NeoPixel (pin 18)** — connection / status pixel; turned green when `iot_isconnected` is true (inferred from the extra `setserialrgb(18, …)` calls in the newer variants)
- **IN1=34, IN2=33, IN5=39 (or IN4=39 in the in4 variant)** — analog direction
- **TP1=12** — reset
- **OLED** — I2C 0x3D
- **WiFi** — ESP32 station mode to home AP; MQTT to `io.adafruit.com:1883`

## 5. Patterns demonstrated
- **Optional IoT via `iot_isconnected` guard** — every `iotplatform_publish` and `iotplatform_getdata` lives inside an `if iot_isconnected` so the game runs offline.
- **Setup-only blocks** — `wifi_set` and `iotplatform_login` emit empty bodies; all their work is in synthesized `setups_` calls. The user can place them anywhere in the workspace and they still take effect at boot.
- **Subscribe-then-poll** — `iotplatform_getdata("feed")` returns the most recent value cached by `mqttGetData`; safe to call every tick.
- **Multi-timer scheduling** — the Nov variants split the loop into 3 independent `timer_every` instances (game step, network, HUD). Mind the firmware cap of 12 timers and the Ottoky reservation of IDs 0/1.

## 6. Gotchas / version notes
- **`wifi_set` hardcodes SSID/password** in the XML — an LLM remixing this code must replace these with the user's credentials.
- **Adafruit IO username/key** are in `iotplatform_login`. Each board needs its own credentials.
- **MQTT topic prefix** is `<user>/f/`; feed names ("snake_score", "snake_cmd") are user-scoped.
- **Three `timer_every` blocks** in the Nov variants → 3 timer IDs consumed (slots 2, 3, 4 — IDs 0/1 reserved for Ottoky). Adding more timers in remixed code: watch the cap of 12.
- The IN4 variant uses field `input_number=39` (same numeric value as IN5; the label "IN4 vs IN5" is just author intent — the firmware treats them identically given the value 39).
- **`muteout` bug** (from block-dictionary) does not apply here — this family does not use audio.
- The Sept 27 build (`tokysnake_final_forv3iot_sept27.xml`) has the fewest IoT timers (1) — closest to "minimum viable IoT".

## 7. MCP authoring guidance
- To **add IoT to any existing game**: copy the `wifi_set` + `iotplatform_login` pair into the workspace; everywhere you want network I/O, wrap it in `if iot_isconnected`.
- **Safe to vary**: SSID/password, MQTT user/key, feed names, publish payload format, gate condition (e.g. publish on every step vs only on game over).
- **Safe to swap**: replace `iotplatform_publish(score)` with a JSON-ish `text_join_str_num` payload to publish multiple fields.
- **Risky**: removing the `iot_isconnected` guard — `iotplatform_publish` on a disconnected MQTT client silently no-ops in firmware but adds latency.
- **Don't**: combine this family with Pixy2 blocks; both want the head port. Sonar is also off-limits.

## 8. Variants in this family
| File | Date | Distinct | Status |
|---|---|---|---|
| `tokysnake_iotv3_nov3a.xml` | Nov 3 | Latest, 2643 blocks, 3 timers, max HUD polish | Working |
| `tokysnake_iotv3_in4_nov02.xml` | Nov 2 | IN4-routed direction input | Working |
| `tokysnake_iotv3_oct18.xml` | Oct 18 | Same 2631 block count as in4 variant, IN5 routing | Working |
| `tokysnake_final_forv3iot_sept27.xml` | Sept 27 | Earliest, 1 timer only, simplest IoT | Working |

## 9. Representative XML snippet
The IoT publish-on-game-over pattern (transcribed shape):
```xml
<block type="controls_if">
  <value name="IF0">
    <block type="logic_operation">
      <field name="OP">AND</field>
      <value name="A">
        <block type="variables_get"><field name="VAR">gameOver</field></block>
      </value>
      <value name="B">
        <block type="iot_isconnected"></block>
      </value>
    </block>
  </value>
  <statement name="DO0">
    <block type="iotplatform_publish">
      <field name="feed">snake_score</field>
      <value name="data">
        <block type="variables_get"><field name="VAR">score</field></block>
      </value>
    </block>
  </statement>
</block>
```
And the setup-time bootstrap (these two blocks can sit anywhere in the workspace; the Arduino generator hoists their effects into `setup()`):
```xml
<block type="wifi_set">
  <field name="ssid">your_wifi</field>
  <field name="pass">your_pass</field>
</block>
<block type="iotplatform_login">
  <field name="user">adafruit_user</field>
  <field name="key">adafruit_key</field>
</block>
```
