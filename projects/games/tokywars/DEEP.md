# TokyWars — Deep Dive

## 1. Overview
TokyWars is Ben's space-wars / arcade-shooter game (1639 blocks, single file `ben_tokywarsv2_jan30a.xml`, stored in the Community codes folder). It is the only file in the games-A batch that uses **`math_single` heavily** (42 calls — for sin/cos/sqrt/abs) — strong evidence of **trigonometric/vector physics** for ship/projectile motion.

What's clever:
- **Vector physics on Tokymaker** — `math_single` for sin/cos lets the ship thrust at arbitrary angles, rather than the usual 4-direction grid movement seen in Snake/Pong/Tetris.
- **Pure line-art rendering** — 14 `screen_drawline` calls compose the ship outline and projectiles, no sprite tables.
- **Multi-axis analog control** — 6 `read_input` spread across 5 IN pins for rotate/thrust/strafe/etc.

## 2. Architecture
```
+------------------------------------------------------------+
| init: ship pos, vx, vy, angle; enemy/projectile arrays     |
+------------------------------------------------------------+
| main_repeat (50 ms)                                        |
|   - if timer_every(10 ms): physics tick                    |
|       ship.angle = map(read_input IN1)                     |
|       if read_input IN3 > 50: thrust along (cos, sin)      |
|       integrate ship pos                                   |
|       if istouchclicked(TP2): spawn projectile             |
|       update projectiles (static_array)                    |
|       update enemies (static_array)                        |
|       collision_check (math_single distance?)              |
|   - clear_screen                                           |
|   - draw_ship() via screen_drawline x N                    |
|   - draw projectiles, enemies via screen_drawline          |
|   - update_screen                                          |
|   - NeoPixel damage HUD: clr + setserialrgb x N            |
+------------------------------------------------------------+
```

## 3. Block-by-block walkthrough

### Setup
Initial `variables_set` cascade — ship coordinates, velocity, angle, lives, score. `static_array_set` × 14 seeds the projectile and enemy pools (the high `static_array_get` count of 24 implies frequent reads, consistent with pool iteration per frame).

### Input
- `read_input` × 6 across IN1=34, IN2=33, IN3=32, IN4=39, IN5=35. With 5 INs and 6 reads, one input is read twice — likely IN1 (angle) read for both magnitude and threshold check.
- `istouchclicked(TP2=14)` × 1 — fire / event.

### Physics
- `math_single` × 42: `Blockly.Math.functions` includes SIN, COS, TAN, ASIN, ACOS, ATAN, SQRT, ABS, LN, LOG10, EXP, POW10, ROUND, ROUNDUP, ROUNDDOWN. 42 calls is consistent with: 2× per frame for ship thrust (sin + cos of angle) and additional uses for projectile spawn vectors and distance checks.
- `math_arithmetic` × 267 — the largest math-block volume in the games-A batch, consistent with vector arithmetic on many entities.

### Rendering — OLED
- `screen_drawline` × 14: ship outline (2–3 lines), plus per-projectile and per-enemy line segments.
- `screen_setcursor` × 11, `screen_settextsize` × 3, `print_screen` × 6, `clear_screen` × 4, `update_screen` × 4.

### NeoPixel
- 30× `setserialrgb` on OUT1=23 and OUT2=26 — a side-bar HUD (likely damage / score visualisation). 11× `clrserialrgb` clears the bars per frame.
- 3× pin=18 — on-head LED.

### Logic
- `controls_if` × 93, `logic_compare` × 64, `logic_operation` × 11, `logic_negate` × 6. The 6 `logic_negate` is unusual — used to compose "NOT ahead of ship" or "NOT alive" conditions.

## 4. Hardware wiring
- **OUT1 (pin 23)** — NeoPixel side bar A
- **OUT2 (pin 26)** — NeoPixel side bar B
- **On-head NeoPixel (pin 18)** — status pixel
- **IN1=34, IN2=33, IN3=32, IN4=39, IN5=35** — multi-axis analog
- **TP2 (pin 14)** — fire
- **OLED I2C 0x3D** — vector graphics
- **No sonar, no Pixy, no IoT, no audio, no motor shield**

## 5. Patterns demonstrated
- **Vector physics with `math_single`** — the only example in this batch. sin/cos for direction, integration into velocity, velocity into position.
- **Static-array pools for projectiles/enemies** — fixed-size lists indexed by `repeat_counter`, recycled on death/off-screen.
- **OLED line-art** as a graphics style — `screen_drawline` from p1 to p2; build complex shapes from primitives.
- **Multi-axis analog control** — 5 IN pins repurposed for distinct game actions (rotate, thrust, strafe, etc.).
- **`logic_negate` for inverse predicates** — readable inversion of comparisons.

## 6. Gotchas / version notes
- **`math_single` field**: the operator (`SIN`, `COS`, `SQRT`, `ABS`, ...) is in a dropdown — an LLM remixing should preserve the `<field name="OP">SIN</field>` form.
- **No `procedures_def*`** (3 `procedures_callnoreturn` show up in the count but no defs — likely 0 procedures in the file; double-check before remixing).
- Wait — the count summary shows `procedures_callnoreturn` was not in the top blocks for tokywars. Re-check: the top counts are dominated by math, variables, controls. So this file is **monolithic with no procedures** — all 1639 blocks inline. An LLM adapting this should consider extracting procedures first.
- **No `timer_every` UNIT field** check the period=10 ms is in ms not seconds.
- **Pins 23 & 26 are NeoPixel-claimed** — cannot use for motor output or PWM `output` simultaneously.
- **TP2 only**: TP1 and TP3 are unused. An LLM adding reset/menu can take TP1 or TP3 without conflict.
- **No audio**: a real "wars" game would add `playnote`/`playtone` for laser sounds.

## 7. MCP authoring guidance
- **Use this file as a reference for vector physics** when the user asks for asteroid-style, gravity-well, or any "free movement at an angle" gameplay.
- **Safe to vary**: ship size (the `screen_drawline` coords), thrust strength (the multiplier on cos/sin), pool sizes (static_array indices), NeoPixel HUD style.
- **Safe to add**: `playtone` on a free output pin (OUT4=5 or OUT5=27) for laser sounds.
- **Risky**: replacing the 42 `math_single` calls with arithmetic approximations — the angle math depends on real sin/cos.
- **Don't**: enable Pixy or sonar (head port unused but `dotdrv_init` would steal OUT5, also unused so safe). Avoid putting `output` PWM on OUT1/OUT2 (NeoPixel pins).

## 8. Variants in this family
| File | Author | Distinct | Status |
|---|---|---|---|
| `ben_tokywarsv2_jan30a.xml` | Ben (in Community codes) | Sole file, v2 Jan 30, 1639 blocks | Working |

## 9. Representative XML snippet
The vector-thrust idiom (transcribed shape):
```xml
<block type="controls_if">
  <value name="IF0">
    <block type="logic_compare">
      <field name="OP">GT</field>
      <value name="A">
        <block type="read_input"><field name="input_number">32</field></block>  <!-- IN3 thrust -->
      </value>
      <value name="B">
        <block type="math_number"><field name="NUM">50</field></block>
      </value>
    </block>
  </value>
  <statement name="DO0">
    <block type="math_change">
      <field name="VAR">vx</field>
      <value name="DELTA">
        <shadow type="math_number"><field name="NUM">0</field></shadow>
        <block type="math_arithmetic">
          <field name="OP">MULTIPLY</field>
          <value name="A">
            <block type="math_single">
              <field name="OP">COS</field>
              <value name="NUM">
                <block type="variables_get"><field name="VAR">angle</field></block>
              </value>
            </block>
          </value>
          <value name="B">
            <block type="math_number"><field name="NUM">0.1</field></block>
          </value>
        </block>
      </value>
      <next>
        <block type="math_change">
          <field name="VAR">vy</field>
          <value name="DELTA">
            <block type="math_arithmetic">
              <field name="OP">MULTIPLY</field>
              <value name="A">
                <block type="math_single">
                  <field name="OP">SIN</field>
                  <value name="NUM">
                    <block type="variables_get"><field name="VAR">angle</field></block>
                  </value>
                </block>
              </value>
              <value name="B">
                <block type="math_number"><field name="NUM">0.1</field></block>
              </value>
            </block>
          </value>
        </block>
      </next>
    </block>
  </statement>
</block>
```
The ship-line render:
```xml
<block type="screen_setcursor">
  <value name="x"><block type="variables_get"><field name="VAR">ship_x</field></block></value>
  <value name="y"><block type="variables_get"><field name="VAR">ship_y</field></block></value>
  <next>
    <block type="screen_drawline">
      <value name="nextX">
        <block type="math_arithmetic">
          <field name="OP">ADD</field>
          <value name="A"><block type="variables_get"><field name="VAR">ship_x</field></block></value>
          <value name="B">
            <block type="math_arithmetic">
              <field name="OP">MULTIPLY</field>
              <value name="A">
                <block type="math_single">
                  <field name="OP">COS</field>
                  <value name="NUM"><block type="variables_get"><field name="VAR">angle</field></block></value>
                </block>
              </value>
              <value name="B"><block type="math_number"><field name="NUM">8</field></block></value>
            </block>
          </value>
        </block>
      </value>
      <value name="nextY">...analogous with SIN...</value>
    </block>
  </next>
</block>
```
