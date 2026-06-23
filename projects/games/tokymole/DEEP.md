# TokyMole — Deep Dive

## 1. Overview
TokyMole is Ben's Whack-a-Mole game (1055 blocks, single file). Moles spawn in five "holes" (one per analog input IN1..IN5); the player must press the correct hole within a timeout. Hits and misses are signalled with `playnote`/`playtone` tunes; score is mirrored to Adafruit IO via `iotplatform_publish`, gated by `iot_isconnected` for offline tolerance.

What's clever:
- **Five-input fan-out** — `read_input` × 5 (IN1..IN5 = pins 34/33/32/39/35) parallel-polled each tick.
- **Two-tier audio** — 18 `playnote` for melodic hit/miss tunes + 5 `playtone` for harsher buzz events.
- **9 procedures, 13 calls** — cleaner than TokyBird's flat structure; comparable to TokyConnect5's procedural style.
- **IoT scoreboard** mirrors the `tokysnake-iot` pattern (publish-on-event gated by `iot_isconnected`).

## 2. Architecture
```
+------------------------------------------------------------+
| setup (synthesized): wifiStart, mqttStart                  |
+------------------------------------------------------------+
| main_repeat (50 ms)                                        |
|   - call spawnMoleIfNeeded()       // procedure            |
|   - for hole in 1..5:                                      |
|       if mole_active[hole]:                                |
|         if read_input(IN_h) > threshold: call playHit()    |
|         elif time_in_hole > timeout: call playMiss()       |
|   - if score_changed and iot_isconnected:                  |
|         iotplatform_publish("mole_score", score)           |
|   - call drawHud()                                         |
+------------------------------------------------------------+
| 9 procedures: spawnMoleIfNeeded, playHit, playMiss,        |
|               drawHud, publishScore, resetGame,            |
|               playRoundStart, playRoundEnd, helper         |
+------------------------------------------------------------+
```

## 3. Block-by-block walkthrough

### Setup
- `wifi_set` + `iotplatform_login` push WiFi + Adafruit IO into `setup()`.
- Initial `variables_set` cascade defines score, level, mole-active flags, timeouts.
- `static_array_set` × 14 — preload mole positions / timing tables.

### Input poll (per hole)
- `read_input` × 5 (one per IN pin). Each compared to a threshold via `logic_compare` (79 compares in the file — large because each hole tests multiple conditions: active? pressed? timed out?).
- 5 inputs with field values 34, 33, 32, 39, 35 = IN1..IN5 in order.

### Audio
- **`playnote` × 18**: melodic sequences. Field `output_number=23` (OUT1) — same pin as the NeoPixel? Let's check: `output_number=23` count ×23 (across playnote + clrserialrgb), so yes, OUT1 is shared between the buzzer and the NeoPixel strip. The author plays the strip and the speaker on the same wire — they share pin 23 by alternating in time.
- **`playtone` × 5**: raw frequency tones for round-end / power-up.
- **`muteout` × 1**: explicit silence.
- Many `playnote` instances are sequenced inside procedures (`playHit`, `playMiss`) — each procedure plays a short tune.

### NeoPixel
- 3 `setserialrgb` + 9 `clrserialrgb`. The 9 clears suggest the strip is reset frequently — likely each frame to display only currently-active moles.
- On pins 23, 25, 26 (OUT1/3/2) and 18 (on-head) — a small RGB indicator strip per hole plus a head status pixel.

### IoT
- 1 `wifi_set`, 1 `iotplatform_login`, 1 `iotplatform_publish` ("mole_score"), 1 `iotplatform_getdata` ("mole_cmd"?), 1 `iot_isconnected` gate.

### Procedures (9)
Inferred names from structure:
- `spawnMoleIfNeeded` — picks a random hole, sets active flag.
- `playHit` — short ascending `playnote` sequence.
- `playMiss` — short descending `playnote` sequence.
- `drawHud` — OLED text + `screen_drawcircle` decorations.
- `publishScore` — `iotplatform_publish` inside `iot_isconnected` guard.
- `resetGame` — clear flags, zero score.
- `playRoundStart` / `playRoundEnd` — fanfare tunes.
- Plus one helper utility.

### HUD
- `print_screen` × 20, `screen_setcursor` × 18, `screen_settextsize` × 15, `screen_drawcircle` ×?, `update_screen` × 5 per frame.

## 4. Hardware wiring
- **OUT1 (pin 23)** — buzzer (`playnote`/`playtone`/`muteout`) AND NeoPixel strip. Author multiplexes these in time.
- **OUT2 (pin 26), OUT3 (pin 25)** — NeoPixel accents (5 + 5 `clrserialrgb` references hit pin 26/25).
- **On-head NeoPixel (pin 18)** — status pixel.
- **IN1=34, IN2=33, IN3=32, IN4=39, IN5=35** — five "hole" buttons (analog).
- **OLED I2C 0x3D** — HUD.
- **WiFi + MQTT** to `io.adafruit.com:1883`.

## 5. Patterns demonstrated
- **Multi-input reaction game** — N `read_input` calls, one per input, polled in parallel each tick.
- **`playnote` sequences as tunes** — procedures that emit 3–5 `playnote` blocks back-to-back for hit/miss feedback.
- **Pin-multiplexing buzzer + NeoPixel** on OUT1 — works because `setserialrgb` and `playnote` are temporally separated (NeoPixel during render, audio during event handling). An LLM should be cautious about reproducing this without the discipline.
- **`iotplatform_publish` on score change** gated by `iot_isconnected` — same pattern as `tokysnake-iot`.
- **Mole state in `static_array`** — active flag + spawn timestamp per hole.

## 6. Gotchas / version notes
- **OUT1 dual-mode (audio + NeoPixel)**: same caveat as `tokybird3`. Works in this file because audio events are short and NeoPixel writes happen between them, but a careless edit can cause audible clicks or strip flicker.
- **`muteout` firmware bug**: emits `outTone(pin, 0)`. Works for silence, just noted in the block-dictionary as a workaround.
- **Five `read_input`s polled every 50 ms**: fine on Tokymaker; not a perf issue.
- **`iotplatform_*`** requires WiFi credentials in the XML (`wifi_set` field values). Replace per board.
- **No `timer_every`**: this file uses `repeat_counter` modulo for timing inside `main_repeat` (32 `repeat_counter` references).
- **70 `console_print`** — verbose debug output; will flood serial.

## 7. MCP authoring guidance
- For **simpler whack-a-mole**: drop the IoT (remove `wifi_set`, `iotplatform_login`, `iotplatform_publish`, all `iot_isconnected` gates). Drop the `console_print` calls.
- **Safe to vary**: number of moles (reduce IN count), timeout duration, hit/miss melodies (rewrite the `playnote` sequences in procedures), score formula.
- **Safe to swap**: `read_input` thresholding for `isbuttonclicked(IN_x)` if user wires real buttons.
- **Risky**: replacing the OUT1 audio with a continuous `playtone` while NeoPixel is updating — they'll fight on the pin. Either put audio on OUT4 or OUT5, or accept the time-multiplex discipline.
- **Don't**: combine with `dotdrv_init` (motor shield uses OUT5).

## 8. Variants in this family
| File | Date/ver | Distinct | Status |
|---|---|---|---|
| `tokymole_v5_sept10c_4.3.xml` | Sept 10, v5 | Only file in family — 1055 blocks, full game | Working |

## 9. Representative XML snippet
A typical "playHit" procedure body (transcribed shape):
```xml
<block type="procedures_defnoreturn">
  <field name="NAME">playHit</field>
  <statement name="STACK">
    <block type="playnote">
      <field name="output_number">23</field>
      <field name="octave">5</field>
      <field name="note">C</field>
      <next>
        <block type="playnote">
          <field name="output_number">23</field>
          <field name="octave">5</field>
          <field name="note">E</field>
          <next>
            <block type="playnote">
              <field name="output_number">23</field>
              <field name="octave">5</field>
              <field name="note">G</field>
              <next>
                <block type="math_change">
                  <field name="VAR">score</field>
                  <value name="DELTA"><block type="math_number"><field name="NUM">1</field></block></value>
                </block>
              </next>
            </block>
          </next>
        </block>
      </next>
    </block>
  </statement>
</block>
```
The per-hole input check (transcribed shape):
```xml
<block type="controls_if">
  <value name="IF0">
    <block type="logic_operation">
      <field name="OP">AND</field>
      <value name="A">
        <block type="static_array_get">
          <field name="VAR">0</field>  <!-- mole_active[hole] -->
          <value name="index">
            <block type="variables_get"><field name="VAR">hole</field></block>
          </value>
        </block>
      </value>
      <value name="B">
        <block type="logic_compare">
          <field name="OP">GT</field>
          <value name="A">
            <block type="read_input"><field name="input_number">34</field></block>
          </value>
          <value name="B"><block type="math_number"><field name="NUM">50</field></block></value>
        </block>
      </value>
    </block>
  </value>
  <statement name="DO0">
    <block type="procedures_callnoreturn">
      <mutation name="playHit"/>
    </block>
  </statement>
</block>
```
