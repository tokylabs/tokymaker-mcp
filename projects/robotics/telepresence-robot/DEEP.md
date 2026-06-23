# Telepresence Robot — Deep Dive

## 1. Overview
This is the only rover in the wheeled-robot batch driven entirely over MQTT. A remote web dashboard publishes five numeric feeds to Adafruit IO (`telepresence.up / down / left / right / head`), and the robot interprets each feed as a *duration in tens of milliseconds* for that motion. Every 2 s the robot polls all five feeds, then plays them as a deterministic pulse train; the head servo tracks its feed continuously. There is no gamepad path at all — useful as the canonical "Web-app-as-controller without the BLE bridge" pattern.

## 2. Mechanical model
- Drive: differential two-motor, M1 + M3 on dotDrv shield, battery=1 (3.7 V). Asymmetric power: `up()` runs M1 at `speed` and M3 at `speed+6` to compensate gear/track bias.
- Head: a single servo on dotDrv S1 (logical id=60) reading the inverted feed `150 - head` so the dashboard slider can move the gaze naturally.
- No sensors. No display. No NeoPixel. No ultrasonic — the upload-protection block is `disable_upload`-less, so reflashing is open.

## 3. Control architecture
```
Web dashboard ── MQTT publish ──> io.adafruit.com
                                     │
                                     ▼
              mqttGetData("telepresence.*")  every 2 s into local vars
                                     │
                                     ▼
              flag=true ──> up() down() left() right() stop()
                            each delays for feedValue * (30 or 10) ms
                                     │
                                     ▼   parallel
              outservo 60 = 150 - mqttGetData("telepresence.head")
```
The procedures are called *unconditionally* once `flag` is set — each one always runs for its feed's duration. A feed of 0 means a 0 ms delay (i.e. that direction is skipped this cycle). The fixed sequence up→down→left→right→stop limits actuation to single-direction-at-a-time bursts and prevents runaway.

## 4. Block-by-block walkthrough
**Setup:**
1. `wifi_set ssid="tokylabs" pass="12345678"` — emits `wifiStart()` in setup.
2. `iotplatform_login user="Toky" pass="<feedkey>"` — emits `mqttSetServer/Usr/Topic/Start`.
3. `dotdrv_init battery=1 port=5`.
4. Initialize `horizontal=60`, `speed=60`, then call `stop()` to ensure motors quiescent.

**Procedures:**
- `up()`: M1 fwd, M3 reverse + 6, `delay(up_feed × 30)`.
- `down()`: M1 reverse, M3 forward, `delay(down_feed × 30)`.
- `left()`: M1 fwd, M3 fwd, `delay(left_feed × 10)` — pivot.
- `right()`: M1 reverse, M3 reverse, `delay(right_feed × 10)`.
- `stop()`: M1 power 0, M3 power 0; also restores `outservo 60 = horizontal`.
- `head()`: `outWriteServo(60, 150 - head_feed)` — used both inside the timer block and as a free-running call.

**`main_repeat`:**
- `timer_every(2 s)` → refresh all 5 feeds + set flag.
- If `flag` → up/down/left/right/stop sequence + clear flag.
- Always: call `head()` so gaze tracks even between pulses.

There is a disabled `controls_if` block (likely leftover prototype) that switches on an `advancedment` variable to dispatch to head/up/down/left/right by integer code — superseded by the duration-feed design.

## 5. Hardware wiring
| Symbol | Pin / ID | Role |
|---|---|---|
| dotDrv | OUT5 | Shield link |
| M1 | id=60 | Left/right drive A |
| M3 | id=62 | Left/right drive B |
| S1 | id=60 (servo dispatch) | Head pan |
| WiFi | — | Adafruit IO transport |

Battery 1 = 3.7 V single-cell pack. Note the dual use of logical id 60: as a motor (`output 60`/`outputState 60` → `dotMotorSpeed(0)`) and as a servo (`outservo 60` → `dotServoSet(0)`). The shield routes M1 and S1 to physically distinct headers — they don't conflict.

## 6. Patterns demonstrated
- **MQTT feed as duration**: a numeric MQTT integer interpreted as ms-of-motion rather than a setpoint.
- **Timer-gated polling**: feeds re-read every 2 s, applied as a one-shot pulse train.
- **Asymmetric drift compensation**: `speed+6` on one motor for going straight.
- **Continuous vs discrete actuators in the same loop**: head servo tracks instantly; wheels pulse.
- **Mqtt-as-controller** (vs gamepad/webApp): heavier latency, internet-routable, no BLE pairing.

## 7. Gotchas
- `iotplatform_getdata` returns the **last received value**; if a feed publishes "5" once and never again, every cycle delays 150 ms in that direction. The dashboard *must* zero feeds when the operator releases a button.
- Five MQTT subscribes consume queue slots — keep total subscribes well under the firmware cap.
- Adafruit IO free-tier rate-limits at ~30 publishes/minute per feed; 2 s timer × 5 reads is mostly safe.
- `delay(feed × 30)` inside `up()` blocks `main_repeat` — head servo cannot update during a long motion pulse. Cap dashboard slider at small integers.
- Battery=1 (3.7 V) is conservative; if motors stall under load increase to 2 (7.4 V) and re-tune speed.
- `disable_upload` is **not** used — the bot is reflashable in field. Add it if deploying.

## 8. MCP authoring guidance
To adapt this template:
- Swap MQTT credentials in `iotplatform_login`; topic prefix follows `<user>/f/<feed>`.
- To convert to a gamepad-controlled telepresence: replace the 5 `iotplatform_getdata` reads with `isGamepadButtonPressing` (level) and drop the `flag`/sequence — call the corresponding procedure directly each tick.
- To convert to a webApp typed-bridge: use `webApp_receive`-backed vars (max 3 vars, 0..255). Five directions won't fit — fold up/down/left/right into a single "command" int.
- For lower latency, drop `timer_every` and read feeds every tick — but watch Adafruit rate limits and the firmware's MQTT consumer cost.
- To add IoT-driven head pan/tilt instead of one-axis, subscribe to two feeds and drive two servos in the always-on branch.

## 9. Variants
Single canonical file (the file name indicates v4). No siblings in this family.

## 10. Representative XML snippet
```xml
<block type="timer_every">
  <field name="period">2</field><field name="unit">1000</field>
</block>
<!-- ... inside DO0: -->
<block type="variables_set">
  <field name="VAR">up</field>
  <value name="VALUE">
    <block type="iotplatform_getdata"><field name="feed">telepresence.up</field></block>
  </value>
</block>
```
