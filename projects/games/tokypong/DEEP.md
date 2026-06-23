# TokyPong — Deep Dive

## 1. Overview
TokyPong is a family of six Pong implementations spanning three rendering styles and authored by three contributors (Community codes, root, tracy). The headline file is tracy's `pong2.8_4.2.xml` — a 3254-block, multi-clock, IoT-enabled, procedurally-decomposed program that uses the OLED, the 8×8 LED matrix, multiple NeoPixel strips, and Adafruit IO simultaneously. Smaller siblings drop features progressively, down to `loco-pong-2.xml` — a 132-block one-paddle ball bouncer on the OLED only.

What's clever in pong2.8:
- **Three `main_repeat` blocks** and **three `timer_every` instances** at very different periods (1 ms / 3 ms / 60 ms) split ball physics, input, and network into independent rates.
- **41 user procedures** (`procedures_defnoreturn`) — heaviest procedural decomposition in the games-A batch.
- **`matrix_set_all` × 61** — pre-baked sprite frames switched in like animation cells.

## 2. Architecture (pong2.8)
```
+------------------------------------------------------------+
| setup (synthesized): wifiStart, mqttStart, addSerialRgb x N|
+------------------------------------------------------------+
| main_repeat #1 (50 ms)  - HUD, score, OLED text            |
| main_repeat #2 (50 ms)  - touch buttons (TP1/TP2/TP3)      |
| main_repeat #3 (50 ms)  - serial console / debug           |
|                                                            |
| timer_every  1 ms  - ball physics                          |
| timer_every  3 ms  - paddle input (analog read + map)      |
| timer_every 60 ms  - IoT publish / refresh                 |
|                                                            |
| 41 procedures: drawSprite(), bounce(), serveBall(),         |
|                renderPaddle(), publishScore(), ...         |
+------------------------------------------------------------+
```

For `pong_20.xml` the same shape exists but only **1 `main_repeat`** and **3 procedures**. For `tokypongled_v1.0.xml`, IoT is dropped entirely (no `wifi_set`, no `iotplatform_*`) and the loop is one `main_repeat`. For the Community `tokypong_v2`/`_may19` builds, only the OLED renders Pong with `screen_drawcircle` (no matrix, no NeoPixel).

## 3. Block-by-block walkthrough (pong2.8 emphasis)

### Setup
- `wifi_set` and `iotplatform_login` push WiFi + Adafruit IO bring-up into `setup()`.
- 63 `setserialrgb` calls referencing pins 23 (OUT1) and 25 (OUT3) — the program declares two strips and an on-head LED.
- 4 pins-18 references → on-head NeoPixel uses.

### Input
- `read_input` on IN1=34 (paddle 1) and IN3=32 (paddle 2 or modifier). 22 reads in pong2.8.
- `math_map` converts the 0–100 analog into 1–8 matrix rows.
- `istouchclicked` on TP1=12, TP2=14, TP3=13 — 3 buttons for serve / pause / reset.

### Ball physics (inside `timer_every` 1 ms)
- `math_change` on ball x/y by velocity variables.
- `matrix_get(row, col)` checks the next-frame pixel for collision (paddle or wall).
- On collision, flips velocity sign; on out-of-bounds, increments score and resets ball.

### Paddle update (inside `timer_every` 3 ms)
- Read analog → `math_map` → paddle row variable.
- Re-draws the paddle column by composing a new `matrix_set_all` frame from a sprite-table indexed by `static_array_get`.

### Rendering — matrix
- 61 `matrix_set_all` calls, each emits 8 `matrixSetRowBit(row, bitmask)` calls from a checkbox grid. Effectively a pre-rendered animation table.
- 3 `matrix_get` calls for collision queries.

### Rendering — NeoPixel
- Side strips on OUT1=23 and OUT3=25 highlight active player / score color.
- On-head pin 18 LED as connection indicator.

### Rendering — OLED
- 25 `print_screen` + 14 `screen_println` calls show scoreboard, status, and connection text.
- `screen_settextsize`, `screen_setcursor` style the HUD; `update_screen` flushes.

### IoT
- 1 `wifi_set`, 1 `iotplatform_login`, 1 `iotplatform_publish` (score push), 1 `iotplatform_getdata` (remote command), 4 `iot_isconnected` (one per gate).

### Procedures
41 `procedures_defnoreturn` definitions invoked by 125 `procedures_callnoreturn`. Common shape: small `drawX` / `bounceY` / `resetBall` / `awardPoint` helpers, each pure (no return values needed).

## 4. Hardware wiring
- **OUT1 (23)** — NeoPixel strip A (side bar / score)
- **OUT3 (25)** — NeoPixel strip B
- **On-head NeoPixel (pin 18)** — status / connection LED
- **8×8 matrix** — the global firmware matrix accessed by `matrix_set_all` / `matrix_get`
- **IN1 (34)** — analog paddle 1
- **IN3 (32)** — analog paddle 2 / modifier (pong2.8 only)
- **TP1 (12), TP2 (14), TP3 (13)** — touch buttons (serve / pause / reset) in pong2.8
- **OLED 0x3D** — HUD
- **WiFi + MQTT** to `io.adafruit.com:1883` (pong2.8, pong_20)

No sonar/Pixy used — head port is free.

## 5. Patterns demonstrated
- **Multi-`timer_every` rates** for separation of concerns (1 ms / 3 ms / 60 ms in pong2.8). Mind the timer cap (12) and Ottoky reservation (IDs 0, 1).
- **Sprite-table animation** via `matrix_set_all` — author pre-defines 60+ checkbox-grid frames and switches between them like an animation strip.
- **Procedural decomposition at scale** — 41 procedures with no-return signatures, called by name.
- **`math_map`** to convert analog input (0..100) into a small integer range (e.g. paddle row 1..8).
- **IoT-as-add-on**, gated by `iot_isconnected`, so the game works offline.
- **Multiple `main_repeat`** — Blockly allows independent top-level loop stacks; the firmware concatenates them, so they all run sequentially in the same 50 ms tick.

## 6. Gotchas / version notes
- **`pong2.8_4.2` is the only file in this family with 3 `main_repeat` blocks.** When concatenated by the Arduino generator they run sequentially each tick — *not* truly in parallel. The 1-ms / 3-ms granularity actually comes from `timer_every`, not the multiple main loops.
- **`timer_every` period units**: the XML shows `period=1`, `period=3`, `period=60` — these are in **ms** by default; if the user picks a different unit they'd need a `UNIT` field. Be careful when adapting.
- **`tokypong_v2.xml` and `tokypong_may19.xml` are 1-block apart** — essentially duplicates. The MANIFEST already drops two near-duplicates (`TokyPong_v2a`, a duplicate `TokyPong_V2` archive).
- **Matrix vs OLED scope**: the small Community files draw Pong purely on the OLED (`screen_drawcircle` for the ball, `screen_drawline` for paddles); the LED-matrix variant uses the 8×8 matrix only. They are NOT directly inter-portable.
- **IoT credentials** are baked into `wifi_set` and `iotplatform_login` — must be replaced per board.
- **No `muteout` / `playnote`** — TokyPong is silent.
- **OUT1, OUT3** are NeoPixel-claimed; users adding motors on OUT1/3 will conflict.

## 7. MCP authoring guidance
- For a user asking "make a simple Pong" → start from `loco-pong-2.xml` (132 blocks).
- For "Pong with LED matrix" → `tokypongled_v1.0.xml` (1054 blocks, no IoT).
- For "Pong with IoT scoreboard" → `pong_20.xml` (1772 blocks, modest procedure count).
- For "show me a full-fat Pong" → `pong2.8_4.2.xml`.
- **Safe to vary**: ball speed (timer periods), paddle pin (swap IN1 for another `read_input`), matrix sprite frames (recompose the `matrix_set_all` checkboxes), score feed name, NeoPixel colors.
- **Risky**: removing the per-rate timer and merging physics into a single `main_repeat` — would couple ball speed to render rate.
- **Don't**: enable `dotdrv_init` while OUT1/OUT3 are used as NeoPixel pins.

## 8. Variants in this family
| File | Author | Distinct | Status |
|---|---|---|---|
| `pong2.8_4.2.xml` | tracy | Flagship: matrix + NeoPixel + OLED + IoT + 3 timers + 41 procs | Working |
| `pong_20.xml` | tracy | Matrix + NeoPixel + IoT, 3 procs | Working |
| `tokypongled_v1.0.xml` | tracy | LED-only (matrix + strip), no IoT | Working |
| `tokypong_may19.xml` | Community | OLED Pong, minimal | Working |
| `tokypong_v2.xml` | Community | OLED Pong, 1-block diff from `_may19` | Working |
| `loco-pong-2.xml` | root | OLED bouncing ball demo, no paddle game logic — closer to a tech demo | Working |

## 9. Representative XML snippet
The multi-timer scheduling in `pong2.8_4.2.xml` looks like (transcribed shape):
```xml
<block type="main_repeat">
  <statement name="repeat_code">
    <block type="controls_if">
      <value name="IF0">
        <block type="timer_every">
          <field name="period">1</field>
          <field name="UNIT">millis</field>
        </block>
      </value>
      <statement name="DO0">
        <!-- ball physics: math_change x by vx, y by vy, matrix_get collision -->
      </statement>
      <next>
        <block type="controls_if">
          <value name="IF0">
            <block type="timer_every">
              <field name="period">3</field>
              <field name="UNIT">millis</field>
            </block>
          </value>
          <statement name="DO0">
            <!-- paddle: read_input IN1 -> math_map -> paddle_y -->
          </statement>
          <next>
            <block type="controls_if">
              <value name="IF0">
                <block type="timer_every">
                  <field name="period">60</field>
                  <field name="UNIT">millis</field>
                </block>
              </value>
              <statement name="DO0">
                <!-- iot publish gated by iot_isconnected -->
              </statement>
            </block>
          </next>
        </block>
      </next>
    </block>
  </statement>
</block>
```
