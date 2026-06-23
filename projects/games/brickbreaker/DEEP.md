# Brick Breaker — Deep Dive

## 1. Overview
A 1127-block Arkanoid clone by tracy. It is the largest game in the corpus and the most architecturally polished: 24 named procedures, four 16-element static arrays used as a brick grid, multi-screen splash sequence, animated explosion, paddle physics with edge/paddle/brick bounce, lives, level progression, and full win/lose screens. The XML is a textbook example of how to do "real" game architecture in Tokymaker Blockly without losing readability — the `main_repeat` body is short because each per-frame concern is a procedure call.

## 2. Architecture (state machine, globals, timers)

Globals (declared in XML):

- Ball: `ball_x`, `ball_y`, `ball_move_x`, `ball_move_y` — position and velocity vector.
- Paddle: `paddle_x`, `paddle_width`.
- Bricks: `brick_width`, `brick_height`, `brick_count`, `max_bricks`.
- Explosion: `explode_x`, `explode_y`, `explode_counter`.
- Game: `life`, `level`, `isPause`.
- Scratch: `temp`, `temp2`, `temp3`, `temp4`, `debug1`, `debug2`, `drawSpeed`.

Procedures (24, in XML order):

```
init
init_brickRandomSize
init_brickrows
init_brickRandom
growBrick
doumentation            # (misspelt by author; no-op / comment holder)
debug                   # console_print HUD
splashSlowBorder
splashControls
splashLogo
splashLevel
ball_draw
paddle_draw
Improvements            # (comment holder)
brick_draw
explode_draw
life_draw
bounceEdge
bouncePaddle
bounceBrick
checkButtons
loseOneLife
win_draw
lose_draw
```

No timers (firmware `g_timerId` cap is 12 with 0/1 reserved for Ottoky — this file consumes none of them). Frame pacing: the implicit `main_repeat` 50 ms tick plus four explicit `delayms` calls (used in the splash/lose screens, not in the game loop).

Three `repeat_until` blocks gate the splashes ("press a button to continue") and one of the game-over screens.

State variables form the de-facto state machine:

```
isPause = TRUE  → frame is a no-op (paddle/ball don't move)
brick_count = 0 → win_draw → level++ → call init → splashLevel
life = 0        → lose_draw → halt or restart
```

## 3. Block-by-block walkthrough (setup / input / state / render / network)

### Setup

`init` is the heavyweight initialiser. It cascades into:

- `init_brickrows` to lay out brick rows on a grid.
- `init_brickRandom` (or `init_brickRandomSize`) to assign each cell a random brick durability (0 = empty, ≥1 = brick) using `random` + `static_array_set`.
- `growBrick` is referenced in this chain — likely a helper that expands a seed brick into a contiguous block.
- `brick_count = max_bricks` and ball/paddle/life defaults.

`splashLogo`, `splashControls`, and `splashSlowBorder` are run before the first level via `repeat_until` (wait-for-input gates).

### Input

`checkButtons` is called from the top of every game-loop frame:

- Reads `read_input` (IN1) → maps to `paddle_x`.
- Reads `isbuttonclicked(A)` and `isbuttonclicked(B)` for pause/start/restart actions, toggling `isPause` and re-launching the ball.

### State (per frame)

Inside `main_repeat`, abridged:

```
call checkButtons
if !isPause:
  ball_x += ball_move_x
  ball_y += ball_move_y
  call bounceEdge        # flips ball_move_x / ball_move_y if out of bounds
  call bouncePaddle      # if ball intersects paddle row, flip ball_move_y; nudge x based on hit offset
  call bounceBrick       # walk brick array; if collision → static_array_set 0, brick_count--, spawn explode_*
  if explode_counter > 0: explode_counter -= 1   # explode_draw will animate while > 0
  if ball_y > 64: call loseOneLife
  if brick_count <= 0: call win_draw; level++; call init
```

### Render

```
clear_screen
call ball_draw          # screen_drawcircle at (ball_x, ball_y)
call paddle_draw        # screen_drawline (paddle_x, 60) → (paddle_x+paddle_width, 60)
call brick_draw         # walks the array; for each cell with array > 0 draws a rectangle
call explode_draw       # countdown circles
call life_draw          # mini icons for remaining lives
call debug              # console_print HUD: ball_x, ball_y, debug1, debug2
update_screen
```

`brick_draw` uses `controls_repeat_ext` + `repeat_counter` to walk a flat array, computing `row = (i-1) / cols`, `col = (i-1) % cols`, screen `x = col * brick_width`, `y = row * brick_height` for placement.

### Network

None — no `wifi_set` / `iotplatform_*` / `mqtt*` blocks in the type histogram.

## 4. Hardware wiring (IN/OUT pins, head port, NeoPixel pin 18, OLED I2C 0x3D, mutex constraints)

- **IN1 (pin 34)** — `read_input` for paddle X. One `read_input` block confirmed in the histogram.
- **Buttons A=0, B=1** — `isbuttonclicked` (2 instances). Used in `checkButtons` for pause/launch and in `repeat_until` gates of the splashes.
- **OLED 128x64 at 0x3D** — all `screen_*` blocks. Massive use of `screen_drawline` (19 instances) for paddle and brick outlines; `screen_drawPixel` (4) for the explode animation.
- **No NeoPixel** in this file. No `setserialrgb`/`clrserialrgb`/`updateserialrgb` blocks.
- **No SONAR / no Pixy / no motor shield / no Ottoky** → no mutex concerns. OUT5 and head port are free.

## 5. Patterns demonstrated

- **Procedure-driven architecture**: each per-frame concern is one procedure call. `main_repeat`'s body becomes a flat list of `procedures_callnoreturn`s, which makes the program readable despite 1127 blocks total.
- **Brick grid in a static array**: `static_array_set` to mark a hit, `static_array_get` in `brick_draw` to choose whether to render. Computing 2-D indices via arithmetic on a flat 16-element array (or chained across multiple arrays for `> 16` bricks — the manifest reports four arrays were used judging by the proc names `init_brickrows`, `init_brickRandom`, `init_brickRandomSize`).
- **Splash sequences gated by `repeat_until`**: `repeat_until(isButtonClicked)` is the Tokymaker idiom for "wait for user input here". Three of them in this file.
- **Animated effect via countdown counter**: `explode_counter` decays each frame; `explode_draw` renders different circles based on its value — no separate state machine for the animation.
- **Console-based debug HUD**: 49 `console_print` calls. The author left tracing on; an LLM remixing this should preserve or prune them consciously.
- **Comment-only procedures** (`doumentation`, `Improvements`) — Blockly Editor convention for keeping author notes inside the program rather than in the surrounding file.

## 6. Gotchas / version notes

- Procedure name `doumentation` is misspelt in the XML; do not rename if you remix — Blockly procedure references are name-keyed.
- The file uses `repeat_counter` 70 times — confirms it works both at `main_repeat` scope and at `controls_repeat_ext` scope. Inside `controls_repeat_ext`, `repeat_counter` is 1-based per the block dictionary (`_cnt_+1`); the brick-grid index arithmetic accounts for that.
- `delayms` is used inside splash screens. Inside the active game loop it would slow the frame rate noticeably — beware adding any.
- `console_print` of 49 strings per frame costs serial bandwidth; usually fine, but on slow hosts you can see frames drop. Wrap behind a `debug` flag if you remix.
- No `updateserialrgb` is used, so no auto-flush concern even if a future variant adds NeoPixels.

## 7. MCP authoring guidance — what to swap, what's safe to vary, what breaks

**Safe to vary:**

- Brick grid dimensions (`brick_width`, `brick_height`, rows/cols) — but you must keep total bricks ≤ 16 per static array, or split across multiple arrays (A..G, X, Y, Z give you 10 × 16 = 160 cells max).
- Paddle width, ball speed, ball start position, initial `life`.
- Cosmetic: brick rendering style (rectangle vs filled), explode animation.
- Add a NeoPixel meter for `life` — safe, no existing strip usage to conflict with.
- Add audio: `playnote` on brick hit + `muteout` (see tug-of-war's idiom). The OUT pin is unallocated.

**What breaks:**

- Renaming `doumentation` or any procedure: Blockly stores `mutation name="<exact>"` — renames need to be matched at every call site.
- Replacing `read_input(IN1)` with `math_mapinput SONAR` injects `setHeadPort(0)` and forecloses a future Pixy add-on.
- Adding `updateserialrgb` anywhere — sticky `serialRgbSetUpdateMode(0)`, would require matching `updateserialrgb` after every `setserialrgb`.
- Removing the `brick_count` decrement inside `bounceBrick` — the win condition never triggers and the game stalls at level 1.
- Removing `update_screen` from the render chain — frame buffer never flushes.

**Author choices to keep:**

- The flat-list `main_repeat` body — keep new features as new procedures, not as inline blocks. The block count budget is generous; readability matters more.
- The "init reconstructs everything" pattern at level-up — simpler than diffing.

## 8. Variants table (per file)

| File | Lives | Levels | Bricks | Inputs | Block count |
|---|---|---|---|---|---|
| `xml/brickbreaker_v2.1.xml` | configured by `init` | yes (`level` global, `splashLevel`, post-win re-init) | grid stored in static arrays (`max_bricks` tracked) | IN1 paddle, A/B buttons | 1127 |

Only one file; manifest marks it `version_note: "v2"` so an earlier draft existed but is not in this corpus.

## 9. Representative XML snippet (the thin `main_repeat` body — abridged)

```xml
<block type="main_repeat">
  <statement name="repeat_code">

    <block type="procedures_callnoreturn"><mutation name="checkButtons"/>
    <next>

    <block type="controls_if">
      <value name="IF0">
        <block type="logic_negate">
          <value name="BOOL"><block type="variables_get"><field name="VAR">isPause</field></block></value>
        </block>
      </value>
      <statement name="DO0">
        <!-- ball_x += ball_move_x; ball_y += ball_move_y -->
        <block type="math_change"><field name="VAR">ball_x</field>
          <value name="DELTA"><shadow type="math_number"><field name="NUM">0</field></shadow>
            <block type="variables_get"><field name="VAR">ball_move_x</field></block>
          </value><next>
          <block type="math_change"><field name="VAR">ball_y</field>
            <value name="DELTA"><shadow type="math_number"><field name="NUM">0</field></shadow>
              <block type="variables_get"><field name="VAR">ball_move_y</field></block>
            </value><next>
            <block type="procedures_callnoreturn"><mutation name="bounceEdge"/><next>
            <block type="procedures_callnoreturn"><mutation name="bouncePaddle"/><next>
            <block type="procedures_callnoreturn"><mutation name="bounceBrick"/>
            </block></next></block></next></block>
          </next></block>
        </next></block>
      </statement>
    </block>

    <next>
    <block type="clear_screen"><next>
    <block type="procedures_callnoreturn"><mutation name="ball_draw"/><next>
    <block type="procedures_callnoreturn"><mutation name="paddle_draw"/><next>
    <block type="procedures_callnoreturn"><mutation name="brick_draw"/><next>
    <block type="procedures_callnoreturn"><mutation name="explode_draw"/><next>
    <block type="procedures_callnoreturn"><mutation name="life_draw"/><next>
    <block type="update_screen"/>
    </next></block></next></block></next></block></next></block></next></block></next></block>
    </next></block>

  </statement>
</block>
```

Caption: the entire game-loop body is procedure calls — input, physics, then `clear → draw → update`. Each named procedure is defined elsewhere in the same XML and owns one concern. This is the architecture pattern to copy when authoring any non-trivial Tokymaker game.
