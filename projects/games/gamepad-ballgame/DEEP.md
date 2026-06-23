# Gamepad Ballgame — Deep Dive

## 1. Overview
Four XML files reimplement the same core game — a player at row 60 dodges (and in the most advanced version, shoots at) falling balls — with progressively more sophisticated hardware use and code structure. Together they form a near-perfect "engine vs input vs polish" study: the cheapest version is 226 blocks of inline code; the most advanced is 371 blocks structured around 7 procedures, an array-backed ball pool, and a sprite stored in the global 8x8 matrix. None of the files use IoT or AR — every variant is screen + onboard hardware only.

Important: despite the family name, no file in this family actually uses BLE gamepad blocks (`GamepadSliderInput` / `isGamepadButtonClicked` / `isGamepadButtonPressing`). The "gamepad" name refers to the design (handheld controller layout) realised via touchpads or onboard buttons. An LLM authoring a real BLE-gamepad version of this game would extend this family rather than copy literally.

## 2. Architecture (state machine, globals, timers)

Across the four files there is a stable core variable set:

- `ship` — player X (the player Y is fixed at row ~60).
- `ball1`, `ball2`, `ball3` (+ `ball*_y` via the unnamed scratch vars `x`, `x2`, `x3`) — three falling balls in the inline variants.
- `step`, `speed` — speed parameters.
- `red`, `led` — NeoPixel channel + flag.
- `numero` — generic scratch.
- `flag`, `soundflag`, `gameover` — state booleans.

`gamepad-array-5.xml` adds:

- `player`, `player radius`, `ball size`, `rows`, `x_initial position`, `y_initial_position`, `counter`, `ball_in_collision`, `icon_rows`, `score`, `ball_health`, `shoot_array_pos`, `shoot_speed`.

No timers in any of the four files. No procedures in three of the four; `gamepad-array-5.xml` has 7 procs.

State machine (shared across variants):

```
[ ALIVE ] ── ball lands & overlap ──▶ [ GAMEOVER ]
                                          │
                                          └── on touch / button: re-init  (advanced variant via Game over screen proc)
```

## 3. Block-by-block walkthrough

### `game.xml` (226 blocks) — minimum viable

- Setup: ship=64, three balls offscreen, gameover=FALSE.
- `main_repeat`:
  - `clear_screen`
  - `if istouchclicked(TP1)`: `ship -= step` (left)
  - `if istouchclicked(TP3)`: `ship += step` (right)
  - For each ball: `ball*_y += speed`; if past bottom → reset top with `random` X, `score += 1`.
  - Collision: `|ball*_x - ship| < r AND ball*_y > 56` → `gameover = TRUE`.
  - Render ship, balls, score HUD.
  - `update_screen`.

No audio, no NeoPixel, no procs. Uses one `math_mapinput` (likely SONAR or IN1).

### `game-buttons.xml` (234 blocks) — input swap

- Replaces the two `istouchclicked` with `isbuttonclicked(A)` / `isbuttonclicked(B)`.
- One additional `controls_if` and slightly more `print_screen` blocks (12 vs 12 — same number; the deltas are in `screen_setcursor` and minor tuning).
- Engine is otherwise identical.

### `gamepad_ballgame.xml` (356 blocks) — polish layer

- Adds `setserialrgb` x10 — used to animate the NeoPixel during a hit (a small flashing effect, hence the high count).
- Adds `playtone` + `muteout` for SFX.
- Adds `output` (PWM) x2 — likely buzzer dim/loud or motor pulse.
- Adds 10 `delayms` — gating the SFX animation.
- Adds `clrserialrgb` x1 — clears the LED on death.

This is the variant that demonstrates the **note-then-mute** idiom (`playtone` + `delayms` + `muteout`) and the **NeoPixel as feedback flash**.

### `gamepad-array-5.xml` (371 blocks) — refactor + new feature

Seven procedures:

```
player                       # render the player ship, read input, clamp x
initial ball generation      # seed the ball pool (static_array_set) once
check collision              # walk the ball pool, compare distance to player
check shoot                  # on isbuttonclicked: spawn a shoot at player x
check generate new ball      # respawn an off-screen ball with random x
Game over screen             # full-screen banner; waits for a click; calls reset
check shoot collision        # walk balls, compare to shoots, decrement ball_health
```

Inside `main_repeat`:

```
main_repeat:
  clear_screen
  call player                   # input → ship; render ship
  call check shoot              # if button: place a shoot at ship_x
  controls_repeat_ext (rows):   # animate falling balls from the pool
    static_array_set/get on ball positions
    call check collision
    call check shoot collision
    call check generate new ball
  matrix_set_all (TRUE/FALSE pattern)  # icon sprite for the HUD row
  controls_repeat_ext 8x8:
    if matrix_get(row,col): screen_drawPixel at icon_rows
  print_screen("Score " + score)
  if gameover: call Game over screen
  update_screen
```

Uses `read_input` (1 instance, likely IN1 for difficulty), `isbuttonclicked` x1 (shoot), `istouchclicked` x1 (reset), `repeat_until` x1 (Game-over-screen wait), `math_map` x1, `math_change` x1.

## 4. Hardware wiring

Across all four files:

- **OLED 128x64 at 0x3D** — always.
- **On-head NeoPixel (pin 18, single LED)** — present in `gamepad_ballgame.xml` (10 `setserialrgb` + 1 `clrserialrgb`) and `gamepad-array-5.xml`. None of these files call `updateserialrgb`, so auto-flush stays on for everyone.

Per-file:

| File | Inputs | Audio | Other |
|---|---|---|---|
| `game.xml` | TP1, TP3, IN1 via `math_mapinput` | none | — |
| `game-buttons.xml` | Button A, Button B, IN1, TP1, TP2 | none | — |
| `gamepad_ballgame.xml` | TP1, TP3, IN1 | `playtone` + `muteout`, PWM `output` x2 | NeoPixel SFX animation |
| `gamepad-array-5.xml` | Button A, TP1, IN1 | none directly | NeoPixel + global 8x8 matrix sprite |

No SONAR (the `math_mapinput` blocks use IN1), no Pixy, no motor shield, no Ottoky → no mutex concerns in any variant.

## 5. Patterns demonstrated

- **Engine vs input separation**: switching from `istouchclicked` to `isbuttonclicked` between `game.xml` and `game-buttons.xml` is the cleanest input refactor in the corpus.
- **SFX flash via repeated `setserialrgb`**: `gamepad_ballgame.xml` cycles the NeoPixel through 10 colour states with `delayms` between them — cheap visual feedback without `updateserialrgb`.
- **Note-then-mute idiom**: `playtone(pin, Hz); delay(50); muteout(pin)` — required because of the firmware tone-0 bug; documented in the block dictionary.
- **Ball pool in firmware arrays**: `gamepad-array-5.xml` stores ball state in `static_array_*`; iteration via `controls_repeat_ext` + `repeat_counter`. Number of balls is now a parameter.
- **8x8 matrix as a sprite ROM**: `matrix_set_all` paints a 64-cell sprite into the global matrix; `matrix_get(row, col)` walks it at render time to paint a small icon row (e.g. an enemy or a life indicator).
- **Procedure-factored game**: `gamepad-array-5.xml` is the smaller cousin of `brickbreaker` in this regard.

## 6. Gotchas / version notes

- The family name says "gamepad" but no file in this batch uses `GamepadSliderInput` / `isGamepadButtonClicked`. The block dictionary's gamepad/BLE category is unused here — if an MCP author is asked for "a BLE gamepad game", these files are *templates*, not direct examples.
- Across files, the `ball*_y` coordinates are sometimes called `x`, `x2`, `x3` (scratch). The variable list `['ship','red','step','ball1','numero','x3','x','ball2','x2','ball3','flag','speed']` reuses single-letter scratch as obstacle Ys.
- `gamepad_ballgame.xml`'s `output` (PWM) is used at two pins — likely OUT for a buzzer (audio amplifier) plus one for an LED. None of these conflict with NeoPixel pin 18.
- `gamepad-array-5.xml`'s `repeat_until` in the Game-over screen blocks the main loop until input — standard Tokymaker idiom but worth flagging when reading the call graph.

## 7. MCP authoring guidance

**Safe to vary:**

- Number of balls (in inline variants, clone the per-ball trio; in the array variant, change the ball-pool size and the `controls_repeat_ext` TIMES — must stay ≤ 16 per static array).
- Input layer (touch / button / `read_input` / real `isGamepadButtonClicked` / `GamepadSliderInput` for slider).
- SFX details: change `playtone(Hz)` or convert to `playnote(octave, note)`.
- NeoPixel colour palette during the hit flash.
- Player Y (currently fixed at 60); could be analog-driven to make this a 2D dodger.

**What breaks:**

- Removing `muteout` after `playtone` leaves the tone stuck (firmware bug).
- Adding `updateserialrgb` anywhere flips `serialRgbSetUpdateMode(0)` and requires explicit `updateserialrgb` after every `setserialrgb` — cascade-breaks all four files' LED code.
- In `gamepad-array-5.xml`, omitting the `matrix_set_all` before `matrix_get` reads stale matrix state (the firmware matrix persists between calls).
- Wiring real gamepad blocks (`isGamepadButtonClicked` etc.) requires the BLE channel; `webApp_receive` shares the same channels (max 3 receive vars total, ints 0..255).

**Author choices to keep:**

- The "ship at fixed row 60" layout — leaves room for HUD at the top.
- The `score += 1` on ball reset — same as avoid-the-wall — keeps a unified "ball-passed" metric across the family.
- In `gamepad-array-5.xml`, the procedure split (`player`, `check collision`, `check shoot`, `check generate new ball`, `check shoot collision`, `Game over screen`) is exemplary — keep this split when adding new features.

## 8. Variants table (per file)

| File | Author | Blocks | Inputs | Audio | NeoPixel | Arrays | Matrix | Procs | Notes |
|---|---|---|---|---|---|---|---|---|---|
| `xml/game.xml` | root | 226 | TP1, TP3, IN1 | no | no | no | no | 0 | Minimum viable |
| `xml/game-buttons.xml` | root | 234 | A, B, IN1, TP1, TP2 | no | no | no | no | 0 | Input swap |
| `xml/gamepad_ballgame.xml` | root | 356 | TP1, TP3, IN1 | playtone+muteout, PWM `output` x2 | yes (10 setserialrgb, 1 clrserialrgb) | no | no | 0 | SFX + LED flash polish |
| `xml/gamepad-array-5.xml` | gamepad | 371 | A, TP1, IN1 | no | yes | yes (ball pool) | yes (icon row) | 7 | Refactor + shooting feature |

## 9. Representative XML snippet (advanced variant: procedure-driven main loop, abridged)

```xml
<block type="main_repeat">
  <statement name="repeat_code">
    <block type="clear_screen"><next>
    <block type="procedures_callnoreturn"><mutation name="player"/><next>
    <block type="procedures_callnoreturn"><mutation name="check shoot"/><next>

    <!-- walk the ball pool -->
    <block type="controls_repeat_ext">
      <value name="TIMES"><block type="variables_get"><field name="VAR">rows</field></block></value>
      <statement name="DO">
        <!-- ball_y[i] += speed; if off-screen: call check generate new ball -->
        <block type="static_array_set">
          <field name="name">0</field>          <!-- array A: ball_y -->
          <value name="index"><block type="repeat_counter"/></value>
          <value name="data">
            <block type="math_arithmetic"><field name="OP">ADD</field>
              <value name="A"><block type="static_array_get">
                <field name="name">0</field>
                <value name="index"><block type="repeat_counter"/></value>
              </block></value>
              <value name="B"><block type="variables_get"><field name="VAR">speed</field></block></value>
            </block>
          </value>
          <next>
            <block type="procedures_callnoreturn"><mutation name="check collision"/><next>
            <block type="procedures_callnoreturn"><mutation name="check shoot collision"/><next>
            <block type="procedures_callnoreturn"><mutation name="check generate new ball"/>
            </block></next></block></next></block>
          </next>
        </block>
      </statement>
      <next>
        <!-- icon row from the global 8x8 matrix -->
        <block type="matrix_set_all">
          <!-- 64 booleans D00..D77 forming the sprite -->
        </block>
        <next>
          <block type="text_join_str_num">
            <!-- score HUD -->
          </block>
          <next>
            <block type="controls_if">
              <value name="IF0"><block type="variables_get"><field name="VAR">gameover</field></block></value>
              <statement name="DO0">
                <block type="procedures_callnoreturn"><mutation name="Game over screen"/></block>
              </statement>
              <next>
                <block type="update_screen"/>
              </next>
            </block>
          </next>
        </block>
      </next>
    </block>

    </next></block></next></block></next></block>
  </statement>
</block>
```

Caption: thin `main_repeat` body — call `player` (input + render), `check shoot`, then iterate the array-backed ball pool calling the per-ball procedures, paint a sprite from the 8x8 matrix, and `update_screen`. This file is the closest match in the Games corpus to `brickbreaker`'s procedure-driven style.
