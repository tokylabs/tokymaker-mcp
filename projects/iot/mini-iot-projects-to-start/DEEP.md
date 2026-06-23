# Mini IoT Projects to Start — Deep Dive

## 1. Overview & teaching goal
`mini-iot-projects-to-start.xml` is the Tokymaker canonical Adafruit-IO starter pack: a shared **`wifi_set` + `iotplatform_login` header** placed at the top of the workspace, followed by **five independent `main_repeat` sub-projects** sitting side-by-side on the canvas. Sub-project #1 is enabled (the "default demo"); #2–#5 are `disabled="true"` snippets the student enables one at a time.

Together the five snippets exercise the entire Tokymaker IoT block set — `wifi_set`, `iotplatform_login`, `iotplatform_publish`, `iotplatform_getdata`, `iot_isconnected`, plus `timer_every` for cadence — in 109 blocks. This is the **single best LLM-cloning seed for any Tokymaker IoT generation request**: every idiom is present, none in more than 30 blocks.

Originally located at `projects/iot/tokyiot-demo/xml/mini_iot_projects_to_start.xml`. A near-byte-identical sibling (`iot-examples-to-start.xml`, md5 `cf23f56a…`) was dropped — diff was three cosmetic/triv fields.

## 2. Architecture
The workspace has three groups of top-level blocks:

1. **Connection header** (`wifi_set` chained into `iotplatform_login`). Both ship with template placeholders ("Your home wifi name (no spaces, please)", "your adafruit username", "find your key at io.adafruit.com and paste it here"). At code-gen time these hoist into Arduino `setup()`: `wifi_set` → `WiFi.begin(ssid, pass)`, `iotplatform_login` → `mqttSetServer/mqttSetUsr/mqttSetTopic/mqttStart`.

2. **Five `main_repeat` sub-projects** (one of them enabled, four disabled). Each independently does the connection-gated render pattern: an outer `controls_if(iot_isconnected)` with `mutation else="1"` flips the on-head NeoPixel green vs red, then the body runs the actual demo behaviour.

3. *(No third group — there are no procedures, no shared variables.)*

There is **one common idiom** every sub-project copies: the connection-state indicator. The first `controls_if` in each sub-project's `main_repeat` is:
```
if iot_isconnected:
  setserialrgb(pin=18, r=0, g=20, b=0, index=1)   # dim green
else:
  setserialrgb(pin=18, r=20, g=0, b=0, index=1)   # dim red
```
This is `patterns.md` §10.9 (`iot_isconnected` reconnect gate) made concrete. The LED uses dim values (20) instead of 100 so the device is not visually fatiguing during dev.

## 3. Catalogue of sub-projects

| # | title (from author comment) | block-count | enabled? | what it teaches | hardware | feed(s) |
|---|---|---|---|---|---|---|
| 1 | Publish IN1 (light) + IN3 (rotation) every 5 s | ~28 | **enabled** | publish-on-timer (canonical cadence), multi-feed publish chain | IN1 + IN3 + on-head NeoPixel | pub `sensors.light`, pub `sensors.rotation` |
| 2 | Show the `sensors.button` feed value on the OLED | ~21 | disabled | subscribe-and-display (`iotplatform_getdata` + `text_join_str_num` + OLED frame) | OLED + on-head NeoPixel | sub `sensors.button` |
| 3 | Show "Yay!" only when `sensors.button == 1` | ~25 | disabled | subscribe-and-actuate via `logic_compare`; conditional OLED render | OLED + on-head NeoPixel | sub `sensors.button` |
| 4 | Servo angle = `sensors.slider` (0..180) | ~17 | disabled | subscribe-to-actuator, value-as-setpoint (slider → angle) | OUT1 servo + on-head NeoPixel | sub `sensors.slider` |
| 5 | Publish IN1..IN5 every 12 s | ~30 | disabled | five-channel fan-out logger; multi-feed publish chain on one `timer_every` | IN1..IN5 + on-head NeoPixel | pub `sensors.in1`..`sensors.in5` |

`grep -o '<block type="main_repeat"' = 5`; `grep -o 'disabled="true"' = 4`. The shared connection header (`wifi_set` + `iotplatform_login`) is not counted as a sub-project because it has no `main_repeat`.

## 4. Per-sub-project walkthrough

### 4.1 Connection header (always-on, before any sub-project)
**Blocks.** `wifi_set(ssid="Your home wifi name (no spaces, please)", pass="Your wifi password (no special characters, please)")` → `iotplatform_login(user="your adafruit username", pass="find your key at io.adafruit.com and paste it here")`.

**Behaviour.** Both blocks hoist into Arduino `setup()`. They run once at boot. The body comments on the workspace reinforce constraints — *"Wifi name with no spaces and no special characters"* and *"Adafruit IO Key from io.adafruit.com"*. The corresponding firmware path: `wifi_set` → `WiFi.begin`; `iotplatform_login` → MQTT broker + topic + start.

**Take-away.** Every Tokymaker IoT program in the corpus uses exactly this two-block header in setup. See `patterns.md` §10.1.

### 4.2 Sub-project #1 — publish-on-timer (light + rotation) — ENABLED
**Comment.** *"Tokymaker: IN1: light sensor, IN3: rotation sensor. Adafruit feed Group: Sensors. Feeds: light and rotation. (feed in small letters!)"*

**Body structure.**
```
main_repeat:
  if iot_isconnected:           # green head LED
    setserialrgb(pin=18, 0,20,0, index=1)
  else:                         # red head LED
    setserialrgb(pin=18, 20,0,0, index=1)
  if timer_every(5, 1000):      # every 5 seconds
    iotplatform_publish(feed="sensors.light",    data=read_input(34))
    iotplatform_publish(feed="sensors.rotation", data=read_input(32))
```

**Take-away.** The single most important IoT pattern in the corpus — `patterns.md` §10.4 (publish-on-timer). Every IoT program with multi-Hz telemetry should clone this. Note:
- The `timer_every(5, 1000)` is `period=5`, `unit=1000ms` → fires once per 5 seconds. (The byte-near-identical sibling that was dropped had `period=4`; everything else identical.)
- **Both publishes run inside the same `timer_every` arm** — they are emitted in one tick, back-to-back. Adafruit IO accepts this happily; the order is publish(light), then publish(rotation).
- The `iot_isconnected` gate is the visual indicator only — it does **not** gate the publish. If the device is offline, the publishes are still attempted and silently queued/dropped by the MQTT layer. To gate the publish itself, wrap the `timer_every` arm inside the connected branch (cross-ref §10.9).

### 4.3 Sub-project #2 — show feed value on OLED
**Comment.** *"Showing in the screen the value of the feed. TOKYMAKER: No sensors needed. ADAFRUIT FEED Group: Sensors, Feeds: button. ADAFRUIT DASHBOARD: One ON OFF switch associated to button feed."*

**Body structure.**
```
main_repeat:
  if iot_isconnected: …green… else: …red…
  clear_screen
  print_screen( text_join_str_num(label="", data=iotplatform_getdata("sensors.button")) )
  update_screen
  delayms(100)
```

**Take-away.** Canonical **subscribe-and-display** pattern. Three points worth highlighting:
- `iotplatform_getdata(feed)` returns the **last value received over MQTT** for that feed. It is cached inside the firmware's MQTT callback; reading it does not hit the network.
- The `text_join_str_num` block with empty label is the canonical way to print a numeric feed value as text.
- The OLED frame is the canonical one (`clear_screen` → `print_screen` → `update_screen` → `delayms`) — cross-ref `patterns.md` §3.1.

### 4.4 Sub-project #3 — conditional message ("Yay!") on subscribe
**Comment.** *"Showing a message in the screen only if the feed sensors.button is equal to 1."*

**Body structure.**
```
main_repeat:
  if iot_isconnected: …green… else: …red…
  if iotplatform_getdata("sensors.button") == 1:
    clear_screen
    print_screen("Yay!")
    update_screen
    delayms(100)
  else:
    clear_screen
    update_screen
    delayms(100)
```

**Take-away.** This is the **subscribe-and-actuate** pattern in its purest, OLED-flavoured form (cross-ref `patterns.md` §10.5). The `logic_compare(EQ)` against `1` makes the feed semantically a boolean — pair with an Adafruit ON/OFF dashboard block. Note the `else` branch *also* calls `clear_screen` + `update_screen` — without that, the previous "Yay!" would stick on the OLED forever after the button is set back to 0.

### 4.5 Sub-project #4 — servo from a dashboard slider
**Comment.** *"Moving one servo motor from the dashboard. OUT1: 180º servo motor. ADAFRUIT FEED Group: Sensors, Feeds: slider. ADAFRUIT DASHBOARD: One slider associated to slider feed. *adjust the slider block from 0 to 180."*

**Body structure.**
```
main_repeat:
  if iot_isconnected: …green… else: …red…
  outservo(pin=23, angle=iotplatform_getdata("sensors.slider"))
```

**Take-away.** The cleanest IoT-to-actuator demo in the corpus: subscribe to a Number feed, drop it straight into `outservo` (cross-ref `patterns.md` §10.5 + §7.2). The author's comment "adjust the slider block from 0 to 180" is the **only** thing the user has to do at the Adafruit IO dashboard — the firmware does no clamping. If the dashboard slider is configured 0..100, the servo only sweeps the lower half of its range.

If MCP-generated derivatives want safety, add a `math_clamp` (or `math_mapinput` 0..180) between `iotplatform_getdata` and `outservo`.

### 4.6 Sub-project #5 — five-channel publisher
**Comment.** *"Sending information from 5 sensors to dashboard. TOKYMAKER: One sensor in each Input. I use rotation as example. ADAFRUIT FEED Group: Sensors, Feeds: in1, in2, in3, in4, in5. *feed in small letters! *you can create the feeds directly from here! *the time is 12 sec instead of 10 as it is not exact. ADAFRUIT DASHBOARD: One graph associated to each feed."*

**Body structure.**
```
main_repeat:
  if iot_isconnected: …green… else: …red…
  if timer_every(12, 1000):
    iotplatform_publish("sensors.in1", read_input(34))   # IN1
    iotplatform_publish("sensors.in2", read_input(33))   # IN2
    iotplatform_publish("sensors.in3", read_input(32))   # IN3
    iotplatform_publish("sensors.in4", read_input(39))   # IN4
    iotplatform_publish("sensors.in5", read_input(35))   # IN5
```

**Take-away.** Multi-channel **fan-out logger** — five publishes chained in one `timer_every` arm. Notes:
- The author's "the time is 12 sec instead of 10 as it is not exact" comment is real wisdom: Adafruit IO free-tier rate-limits at ~30 publishes/min. Five publishes every 12 s = 25/min, safely under the cap. **Adafruit IO free-tier is `patterns.md` §10.11** — always rate-limit-check before generating derivatives.
- The IN1..IN5 GPIO mapping (34/33/32/39/35) matches `hardware-map.md`. Sub-project #5 is the **reference source** for "what GPIO does INx use" — when in doubt, copy from here.
- Feed naming follows `sensors.<channel>` — Adafruit IO treats the dot as a sub-feed delimiter and groups all five under a "sensors" parent (cross-ref `patterns.md` §10.2).

## 5. Hardware wiring summary
| Pin / port | Used in | Block | Role |
|---|---|---|---|
| Wi-Fi radio | header | `wifi_set` | network connect |
| MQTT (TCP 8883) | header | `iotplatform_login` | broker session |
| Pin 18 | every sub-project | `setserialrgb` (index 1) | on-head NeoPixel connection indicator |
| IN1 / GPIO 34 | #1, #5 | `read_input` | analog ch1 |
| IN2 / GPIO 33 | #5 | `read_input` | analog ch2 |
| IN3 / GPIO 32 | #1, #5 | `read_input` | analog ch3 |
| IN4 / GPIO 39 | #5 | `read_input` | analog ch4 |
| IN5 / GPIO 35 | #5 | `read_input` | analog ch5 |
| OUT1 / GPIO 23 | #4 | `outservo` | servo |
| I2C 0x3D | #2, #3 | `print_screen`, `update_screen`, `clear_screen` | OLED |

## 6. Adafruit IO topology
| Feed | Direction | Datatype | Sub-project | Dashboard widget |
|---|---|---|---|---|
| `sensors.light` | publish | Number 0..100 | #1 | line / gauge |
| `sensors.rotation` | publish | Number 0..100 | #1 | line / gauge |
| `sensors.button` | subscribe | Number 0/1 | #2, #3 | ON/OFF switch |
| `sensors.slider` | subscribe | Number 0..180 | #4 | slider (must be set 0..180) |
| `sensors.in1` | publish | Number 0..100 | #5 | graph |
| `sensors.in2` | publish | Number 0..100 | #5 | graph |
| `sensors.in3` | publish | Number 0..100 | #5 | graph |
| `sensors.in4` | publish | Number 0..100 | #5 | graph |
| `sensors.in5` | publish | Number 0..100 | #5 | graph |

All feeds live in the `sensors` group (dot-notation). Cadence is 5 s (#1) or 12 s (#5); subscribe loops run every main-loop tick (~50 ms).

## 7. Patterns introduced (and where they live in `patterns.md`)
- §1.1 — `main_repeat` frame clock (all sub-projects).
- §1.2 — `timer_every` for fixed-period gating (#1, #5).
- §3.1 — OLED canonical frame (#2, #3).
- §4.2 — NeoPixel-as-status-LED on pin 18 (every sub-project, as connection indicator).
- §6.3 — Analog inputs IN1..IN5 (#1, #5).
- §7.2 — `outservo` for standard servos (#4).
- §10.1 — IoT setup-once lifecycle (header).
- §10.2 — Feed naming convention `<group>.<channel>` (every sub-project).
- §10.4 — Publish-on-timer (#1, #5).
- §10.5 — Subscribe-and-actuate single feed (#3, #4) and Subscribe-and-display (#2).
- §10.9 — `iot_isconnected` reconnect gate (every sub-project, visual variant).
- §10.11 — Adafruit free-tier rate-limit caution (#1 at 5 s, #5 at 12 s).

## 8. Gotchas
- **Template placeholders.** SSID, Wi-Fi password, Adafruit username, and Adafruit key are all placeholders — the device boots and immediately fails to connect (red head LED) until the student edits them.
- **No-spaces / no-special-chars warning.** The author's `wifi_set` comment "Wifi name with no spaces and no special characters" is real — the Tokymaker firmware's SSID parsing is brittle. Mention this in any MCP derivative that ships pre-filled SSIDs.
- **The `iot_isconnected` indicator does not gate publishes** in sub-projects #1/#5. If the device is offline, publishes queue/drop silently. To make publishes contingent on connectivity, wrap the `timer_every` arm inside the `iot_isconnected` branch.
- **Subscribe latency.** `iotplatform_getdata` returns the last-known cached value — there is no "wait until next message". If the broker drops the connection, the cached value stays stale until reconnection.
- **Free-tier rate limit.** Adafruit IO free tier is ~30 publishes/min. Sub-project #1 uses 5 s × 2 feeds = 24/min, safe. Sub-project #5 uses 12 s × 5 feeds = 25/min, safe. Any MCP derivative that drops the `timer_every` or speeds it up will throttle. Cross-ref §10.11.
- **`sensors.button` feed type.** The feed must be **numeric** on the Adafruit dashboard side — an ON/OFF switch publishes "1"/"0" but Adafruit IO can be misconfigured to send "ON"/"OFF" strings, which `logic_compare` against `1` will silently never match. Use the dashboard switch's numeric mode.
- **Pin 23 (OUT1) multiplexing.** Sub-project #4 uses pin 23 for `outservo`. If combined with anything else on OUT1 (NeoPixel, `playtone`), expect conflicts (`patterns.md` §13.8).
- **`outservo` accepts arbitrary integers.** Without clamping, a slider feed passing 250 will be written through to the firmware servo write — undefined past the servo's mechanical range. Add `math_clamp(0, 180)` for safety.
- **The 109-block count includes the 44-strong nest of `math_number`** that supply NeoPixel intensities and pin numbers. The actual unique logic is much smaller (~30 blocks of behaviour).

## 9. MCP authoring guidance
- **Primary seed for any "publish a sensor to the cloud" request.** Clone sub-project #1 (single feed) or #5 (multi-channel) and edit feed names + GPIOs.
- **Primary seed for "show a feed value on the OLED".** Clone sub-project #2.
- **Primary seed for "react to a dashboard switch".** Clone sub-project #3.
- **Primary seed for "control an actuator from a dashboard slider".** Clone sub-project #4 (servo) or substitute `outservo` for `output` (PWM motor, audit-corrected: `output(value)` is linearly mapped 0..100 with no firmware deadband; the "<60" rule is generator-side dispatch threshold to native GPIO vs dotDrv).
- **Always copy the connection header verbatim** — every Tokymaker IoT program needs it. Replace the four placeholder strings with the user's values.
- **Always copy the green/red NeoPixel state-indicator** into the top of `main_repeat`. It is the device's only feedback that Wi-Fi+MQTT are healthy without a dashboard open.
- **Always wrap publishes in a `timer_every`** — never publish every tick. Choose period such that `(num_feeds / period_seconds) * 60 < 30` for Adafruit free tier.
- **Always use the dotted `<group>.<channel>` feed name** (Adafruit IO auto-groups them).
- **Default GPIOs**: IN1=34, IN2=33, IN3=32, IN4=39, IN5=35 (memorise from sub-project #5).
- **Disabled-by-default is a teaching pattern.** When generating a multi-example deliverable, follow this file's lead — keep every alternate sub-project `disabled="true"`.

## 10. Variants table
| File | Blocks | Enabled stacks | Disabled stacks | Role |
|---|---|---|---|---|
| `xml/mini-iot-projects-to-start.xml` | 109 | 1 of 5 (+ header) | 4 | canonical Adafruit IO starter pack |

Dropped duplicate: `iot-examples-to-start.xml` (md5 `cf23f56afb324b9eb16fcb7fe117ac76`), differs only in (a) sub-project #1 disabled (so the file is a zero-default tour, not a default-running demo), (b) publish period 4 s vs 5 s, (c) cosmetic comment height. Not preserved in this family — see manifest `duplicates_to_drop`.

## 11. Representative XML snippet — sub-project #1 (publish-on-timer, enabled)
```xml
<block type="main_repeat">
  <statement name="repeat_code">
    <block type="controls_if"><mutation else="1"/>
      <value name="IF0"><block type="iot_isconnected"/></value>
      <statement name="DO0">
        <block type="setserialrgb">
          <field name="pin">18</field>
          <value name="red"><block type="math_number"><field name="NUM">0</field></block></value>
          <value name="green"><block type="math_number"><field name="NUM">20</field></block></value>
          <value name="blue"><block type="math_number"><field name="NUM">0</field></block></value>
          <value name="index"><block type="math_number"><field name="NUM">1</field></block></value>
        </block>
      </statement>
      <statement name="ELSE">
        <block type="setserialrgb">
          <field name="pin">18</field>
          <value name="red"><block type="math_number"><field name="NUM">20</field></block></value>
          <value name="green"><block type="math_number"><field name="NUM">0</field></block></value>
          <value name="blue"><block type="math_number"><field name="NUM">0</field></block></value>
          <value name="index"><block type="math_number"><field name="NUM">1</field></block></value>
        </block>
      </statement>
      <next>
        <block type="controls_if">
          <value name="IF0">
            <block type="timer_every">
              <field name="period">5</field>
              <field name="unit">1000</field>
            </block>
          </value>
          <statement name="DO0">
            <block type="iotplatform_publish">
              <field name="feed">sensors.light</field>
              <value name="data"><block type="read_input"><field name="input_number">34</field></block></value>
              <next><block type="iotplatform_publish">
                <field name="feed">sensors.rotation</field>
                <value name="data"><block type="read_input"><field name="input_number">32</field></block></value>
              </block></next>
            </block>
          </statement>
        </block>
      </next>
    </block>
  </statement>
</block>
```

## 12. Block-ID quick index (intersection with `block-dictionary.md`)
`wifi_set` · `iotplatform_login` · `iotplatform_publish` · `iotplatform_getdata` · `iot_isconnected` · `timer_every` · `main_repeat` · `controls_if` (with `mutation else="1"`) · `logic_compare` · `read_input` · `outservo` · `setserialrgb` · `math_number` · `text` · `text_join_str_num` · `print_screen` · `update_screen` · `clear_screen` · `delayms`.

## 13. Notes from the audit (applied to this DEEP)
- The on-head NeoPixel on pin 18 is a separate addressable pixel, not the plain-GPIO left/right "built-in LEDs" (which are GPIO 4 and 15). All five sub-projects use the pin 18 NeoPixel as their connection indicator — wording above reflects this.
- `output(value)` is linearly mapped 0..100 with no firmware deadband; the "<60" rule belongs to the generator's dispatch threshold (native GPIO vs dotDrv over UART). Relevant note in §9 if MCP generates an `output`-flavoured variant of sub-project #4.
- `iotplatform_login` is hoisted into Arduino `setup()` — there is no per-tick equivalent.
- The dropped sibling `iot-examples-to-start.xml` differed by three cosmetic/trivial fields only; not preserved.
- dotDrv is UART (not I²C); on OUT5/GPIO 27 at 115200 8N1, 2-byte frame protocol. If an MCP derivative of sub-project #4 routes the servo through a dotDrv shield (logical IDs ≥60), the code path is UART, not I²C — relevant if the user's hardware setup mixes shields.
- Pixy I²C address is user-passed (not hardcoded). Not used by this family but worth knowing for combined vision-IoT derivatives.

## 14. MCP intent → sub-project clone matrix
| User says… | Clone | Edits needed |
|---|---|---|
| "publish my temperature sensor every 30 seconds" | §4.2 | Replace IN1/IN3 with the temp sensor pin; change `timer_every` period to 30 |
| "send 5 sensor readings to the dashboard" | §4.6 | Edit feed names and IN pins; consider increasing `timer_every` period for free-tier safety |
| "show the value of an Adafruit feed on the OLED" | §4.3 | Change feed name; optionally add a label string |
| "turn a relay on when a dashboard switch is ON" | §4.4 | Replace OLED render with `output(pin, 100/0)`; keep the `iotplatform_getdata == 1` test |
| "show a 'Yay!' on the OLED when the dashboard switch is on" | §4.4 | Direct clone — only edit the text string |
| "move a servo from a dashboard slider" | §4.5 | Direct clone — possibly add `math_clamp(0,180)` for safety |
| "publish 5 analog sensors with separate feeds" | §4.6 | Direct clone — feed names + cadence |
| "a connected-state indicator on the head LED" | header + first `controls_if` of any sub-project | None — copy verbatim |

For composite requests (e.g., "publish humidity AND react to a dashboard fan-switch"), chain a sub-project #1-style publish with a sub-project #4-style subscribe-actuate — they compose linearly inside one `main_repeat`.

## 15. Anti-patterns to avoid when adapting this starter pack
- **Do not drop the `timer_every`** to "publish faster". Adafruit free tier hard-caps around 30/min; sustained over-rate locks the account.
- **Do not assume `iot_isconnected` gates the publish** — in every sub-project here it only flips the indicator LED. To actually gate the publish, nest the `timer_every` arm inside the `iot_isconnected` true-branch (cross-ref §10.9).
- **Do not interleave OLED frames with publishes inside the same tick**, especially in sub-project #2/#3. The OLED I²C transaction is blocking (~5 ms) and adds jitter to publish cadence. Put the OLED in a separate `timer_every` arm if visual smoothness matters.
- **Do not call `iotplatform_getdata` more than once per tick on the same feed** — the firmware caches the last MQTT-received value; multiple reads are wasted CPU. Read once, store in a variable, branch on the variable.
- **Do not concatenate `outservo` directly with `iotplatform_getdata`** for safety-critical motion — a malformed dashboard slider value (string, NaN, out-of-range int) goes straight to the firmware servo write. Always clamp via `math_mapinput(0, 180)` or `math_clamp` first.
- **Do not edit the placeholder strings to comma-separated lists** ("ssid1,ssid2") thinking `wifi_set` will try alternates — it doesn't; the string is passed verbatim to `WiFi.begin`.
- **Do not assume the `mutation else="1"`** on the connection-state `controls_if` is automatic — it's a Blockly mutation marker. If you build this in JSON without the mutation, only the if-branch survives.
- **Do not delete the `delayms(100)` in sub-projects #2/#3** — without it the OLED redraws at full main-loop speed (~50 ms tick) and may flicker; 100 ms is the empirical sweet spot.

## 16. Sub-project complexity ladder (recommended teaching order)
1. **Header alone** — `wifi_set` + `iotplatform_login`, no `main_repeat`. Flash and verify the device connects (use `iot_isconnected` indicator from any sub-project).
2. **#4 (17 blocks)** — slider → servo. Single-feed subscribe, no OLED, no timer. The cleanest sub-project to learn `iotplatform_getdata`.
3. **#3 (25 blocks)** — switch → OLED message. Adds `logic_compare` and conditional OLED.
4. **#2 (21 blocks)** — feed → OLED live readout. Adds `text_join_str_num`.
5. **#1 (28 blocks)** — `timer_every` publish-on-schedule. Adds cadence; the most common production idiom.
6. **#5 (30 blocks)** — five-channel publisher. Generalises #1.

After all five, the student should be able to combine pub + sub in one `main_repeat` and rate-limit appropriately.

## 17. File metadata
- **md5**: `0656357418f30eda1d0c9704fa035bbc`
- **Total blocks**: 109
- **Top-level stacks**: 6 (2 connection-header chain + 5 sub-projects; 1 sub-project enabled, 4 disabled)
- **`math_number` count**: 44 (≈40% of the file — colour intensities, indices, pin numbers, periods)
- **Variables defined**: 0
- **Procedures defined**: 0
- **Comments**: 6 author-pinned workspace comments (one per sub-project, describing hardware + Adafruit setup + dashboard widgets) + 2 setup-line comments.
