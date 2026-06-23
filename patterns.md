# Tokymaker Patterns — The Idiom Cookbook

This is the master pattern reference for authoring Tokymaker Blockly programs. Every pattern below is grounded in at least one real family's `DEEP.md`. Block IDs are taken from `blocks.json` / `block-dictionary.md`. Family paths are relative to this directory.

**How to use this file (for an LLM author):**
1. Identify what kind of program the user wants (game / IoT / robot / vision / display art / educational module).
2. Jump to Section 14 ("MCP authoring guidance") for a flow-chart-style starting recipe.
3. Then pull in the per-pattern entries from Sections 1–13 that you need (control flow, data structure, display, NeoPixel, audio, input, actuator, robotics, vision, IoT, AR, procedure conventions, anti-patterns).
4. For each pattern: read the **intent**, copy the **canonical example** family, then specialize. Footguns are tagged with **!!**.

**Conventions in this file:**
- `block_id` in backticks names a block from `blocks.json`.
- Family links point to the family's `DEEP.md`.
- "(footgun)" marks a known trap.
- "(corpus-unique)" marks a pattern that appears in exactly one DEEP — useful but cite the source if you copy.

---

## Table of contents

- [Section 1 — Control flow & scheduling](#section-1--control-flow--scheduling)
- [Section 2 — Data structures via static_array](#section-2--data-structures-via-static_array)
- [Section 3 — Display (OLED + matrix)](#section-3--display-oled--matrix)
- [Section 4 — NeoPixel strips](#section-4--neopixel-strips)
- [Section 5 — Audio](#section-5--audio)
- [Section 6 — Input](#section-6--input)
- [Section 7 — Actuators](#section-7--actuators)
- [Section 8 — Robotics & control loops](#section-8--robotics--control-loops)
- [Section 9 — Vision (Pixy2)](#section-9--vision-pixy2)
- [Section 10 — IoT (Adafruit IO / MQTT)](#section-10--iot-adafruit-io--mqtt)
- [Section 11 — AR (browser runtime)](#section-11--ar-browser-runtime)
- [Section 12 — Procedure & module conventions](#section-12--procedure--module-conventions)
- [Section 13 — Anti-patterns & known bugs](#section-13--anti-patterns--known-bugs)
- [Section 14 — MCP authoring guidance](#section-14--mcp-authoring-guidance)
- [Section 15 — LLM-controllable program contract](#section-15--llm-controllable-program-contract)
- [Section 16 — Two-mode control loop (reflash vs slider)](#section-16--two-mode-control-loop-reflash-vs-slider)

---

## Section 1 — Control flow & scheduling

Tokymaker firmware wraps every top-level user statement stack into a synthesized `main_repeat` loop that executes every ~50 ms (a `delay(50)` is emitted at the end of the generated `for` loop — see `block-dictionary.md` "Code-generation Boilerplate"). `repeat_counter` is 1-based and increments once per outer iteration. All scheduling patterns below build on this fact.

### 1.1 The `main_repeat` frame clock

- **Intent:** the universal program skeleton — everything that needs to repeat lives inside `main_repeat`.
- **Blocks:** `main_repeat`, `repeat_counter`, `delayms`.
- **Canonical example:** [`tokysnake/DEEP.md`](projects/games/tokysnake/DEEP.md) — input + step + render in one main loop.
- **Pseudocode:**
  ```
  main_repeat:
    read inputs
    update state
    render
    # implicit delay(50) at end
  ```
- **Variations:**
  - Add `if (repeat_counter % N == 0)` for sub-rate work (Section 1.5).
  - Add `if (timer_every(period))` for time-based gating (Section 1.2).
  - Inline `delayms(ms)` only when blocking is fine (splash screens — [`splash/DEEP.md`](projects/art/splash/DEEP.md)).
- **Footgun (!!):** Multiple `main_repeat` stacks **do not run in parallel** — Blockly concatenates them into one synthesized loop and they execute sequentially every 50 ms. See [`tokypong/DEEP.md`](projects/games/tokypong/DEEP.md) §5: "Blockly allows independent top-level loop stacks; the firmware concatenates them, so they all run sequentially in the same 50 ms tick." `asteroids` keeps a second `main_repeat` `disabled="true"` to document a future branch — copy that hygiene.

### 1.2 `timer_every` — fixed-period gating inside `main_repeat`

- **Intent:** run a body at a target period regardless of the outer 50 ms tick.
- **Blocks:** `timer_every` (returns Boolean, true the tick when the period elapses).
- **Canonical example:** [`tokysnake/DEEP.md`](projects/games/tokysnake/DEEP.md) — 10 ms snake step inside a 50 ms `main_repeat`. Also [`tokybird/DEEP.md`](projects/games/tokybird/DEEP.md) (5 ms physics tick), [`warpdrive/DEEP.md`](projects/games/warpdrive/DEEP.md) (10 ms framerate clamp).
- **Pseudocode:**
  ```
  main_repeat:
    read inputs           # every 50 ms — responsive
    if timer_every(10ms):
      advance_physics()   # decoupled rate
    render                # every 50 ms
  ```
- **Variations:**
  - Multi-rate: `tokypong` uses 1 ms / 3 ms / 60 ms simultaneously ([`tokypong/DEEP.md`](projects/games/tokypong/DEEP.md) §5).
  - Use as a "frame-rate clamp" — wrap the renderer so it skips ticks ([`warpdrive/DEEP.md`](projects/games/warpdrive/DEEP.md) §5: "the body still runs every `main_repeat` tick but is wrapped in an `if timer_every(10ms)`").
- **Footgun (!!):** **16 timers total (`TIMER_MAX=16`), IDs 0 and 1 reserved for Ottoky → 14 user timers (IDs 2..15)** (verified from firmware: gen_device.cpp:343, arduino.js:110). The firmware allocates a `g_timerId` per `timer_every` block (see `block-dictionary.md`). Exceeding the cap silently breaks later timers. If the program imports any Ottoky helper (`ottoky_init`, `ottoky_move`), the first two timers are gone — start counting from 2. Cited in [`tokysnake-iot/DEEP.md`](projects/games/tokysnake-iot/DEEP.md) §5 and [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §2.

### 1.3 Counter-tick scheduling (zero-timer pattern, "Ben pattern")

- **Intent:** generate periodic events without consuming a `timer_every` slot — useful when all 14 user timers are reserved or you want maximum flexibility.
- **Blocks:** plain `variables_set`, `math_change`, `logic_compare`, plus shared variables `Time_Counter_int` and `Time_Counter_Max`.
- **Canonical examples:** [`tokyjukebox/DEEP.md`](projects/audio/tokyjukebox/DEEP.md) §5 ("Beat-clock pattern: counter + threshold + Boolean flag, no `timer_every`"); [`tokyclock/DEEP.md`](projects/clock-timer/tokyclock/DEEP.md) §5 ("Counter-driven tempo: same trick as TokyJukebox, leaves all timer slots free").
- **Pseudocode:**
  ```
  setup:
    Time_Counter = 0
    Time_CounterMax = 20    # 20 ticks of 50 ms = 1 s
  main_repeat:
    Time_Counter += 1
    if Time_Counter >= Time_CounterMax:
      Time_Counter = 0
      do_tick()
  ```
- **Variations:**
  - Decay `Time_CounterMax` per level to ramp difficulty (see [`tokymodules-tutorials/DEEP.md`](projects/educational/tokymodules-tutorials/DEEP.md) §3b — `def_Time_ReduceTime`).
  - Use a `_int` and a `_bool` for "tick fired this frame" semantics.
- **Footgun:** none — but verbose vs `timer_every` for one-off needs. Prefer when you anticipate ≥ 4 different cadences.

### 1.4 Edge-trigger (`*Clicked`) vs level-trigger (`*Pressing`)

- **Intent:** distinguish "the user just pressed" from "the user is holding".
- **Blocks:** `isbuttonclicked` / `isbuttonpressing`, `istouchclicked` / `istouchpressing`, `isGamepadButtonClicked` / `isGamepadButtonPressing`.
- **Canonical examples:**
  - Click-edge for menus / one-shot actions: [`tokyclock/DEEP.md`](projects/clock-timer/tokyclock/DEEP.md) §5 ("Edge-detected inputs via `isbuttonclicked` and `istouchclicked` — built-ins this time, unlike Tokyukelele which rolls its own latches").
  - Press-level for continuous teleop: [`tokytank/DEEP.md`](projects/robotics/tokytank/DEEP.md) §5; [`metal-body-remote-robot`](projects/robotics/) via gamepad `*Pressing` — verified in [`grua/DEEP.md`](projects/robotics/grua/DEEP.md) ("Edge vs level button sensing mixed in one loop").
  - Click-edge mistake call-out: [`ottoky-control-gamepad/DEEP.md`](projects/controllers/ottoky-control-gamepad/DEEP.md) §5 ("Click-edge walk trigger vs press-level (caveat: changes long-press behaviour)").
- **Rule of thumb:**
  - Movement, drive train, fire-while-held → `*Pressing`.
  - Menu navigation, start/reset, toggle, fire-once-per-tap → `*Clicked`.
- **Footgun (!!):** mixing them inconsistently leads to "the robot only nudges one inch per click" or "the menu skips three entries in one press". When in doubt, copy [`grua/DEEP.md`](projects/robotics/grua/DEEP.md) which deliberately uses both in the same program.

### 1.5 `repeat_counter % N` as a frame divider

- **Intent:** sub-rate work without burning a `timer_every` slot.
- **Blocks:** `repeat_counter`, `math_modulo`, `logic_compare` (EQ 0), `controls_if`.
- **Canonical example:** [`tokytetris/DEEP.md`](projects/games/tokytetris/DEEP.md) §5 ("`repeat_counter % N` as a tick divider — alternative to `timer_every`; keeps timer slots free").
- **Pseudocode:**
  ```
  main_repeat:
    if (repeat_counter mod tickDivisor) == 0:
      step_game()
  ```
- **Variations:**
  - Multiple divisors → multi-rate without timers.
  - Use `repeat_counter` directly as a phase variable for animations (see [`ottoky-face-servo/DEEP.md`](projects/robotics/ottoky-face-servo/DEEP.md) §5 — `math_map(repeat_counter, 1, N, park, target)` is a built-in interpolation).
- **Footgun:** `repeat_counter` is 1-based per the block dictionary; off-by-one in your modulo math will silently shift the phase by one tick.

### 1.6 `async_loop` — AR-only frame clock

- **Intent:** AR scene update at browser animation-frame cadence.
- **Blocks:** `async_loop` (replaces `main_repeat` in AR programs).
- **Canonical examples:** [`ar-experiments/DEEP.md`](projects/ar/ar-experiments/DEEP.md) §6, [`ar-iot/DEEP.md`](projects/ar/ar-iot/DEEP.md) §6.
- **Footgun (!!):** **`async_loop` only has a JavaScript generator. It fails on Arduino target.** Use only when the program is intended for the AR (browser) runtime. Cited in `block-dictionary.md` and [`ar-iot/DEEP.md`](projects/ar/ar-iot/DEEP.md) §5 ("Browser-side networking: the only Tokymaker family where networking happens browser-side").

### 1.7 `repeat_until` — wait-for-input gate

- **Intent:** block the main loop on a splash/menu/game-over screen until the user clicks.
- **Blocks:** `repeat_until` + `isbuttonclicked` / `istouchclicked` predicate.
- **Canonical example:** [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §5 ("Splash sequences gated by `repeat_until`: `repeat_until(isButtonClicked)` is the Tokymaker idiom for 'wait for user input here'. Three of them in this file."). Also [`gamepad-ballgame/DEEP.md`](projects/games/gamepad-ballgame/DEEP.md) — game-over screen.
- **Pseudocode:**
  ```
  show_splash()
  repeat_until isbuttonclicked(A):
    pass     # body usually empty or just frame-paints
  ```
- **Footgun:** while inside `repeat_until` the rest of the program — including `timer_every`, IoT keepalive, NeoPixel auto-flush — does not advance. Keep splashes short.

### 1.8 Bounded loop instead of `while`

- **Intent:** Tokymaker Blockly has no `while`; `controls_repeat_ext` has a fixed count. Simulate "while" by running for a safe upper bound and no-op-ing when done.
- **Blocks:** `controls_repeat_ext` + inner `controls_if`.
- **Canonical example:** [`fractal/DEEP.md`](projects/art/fractal/DEEP.md) §6 ("Bounded loop instead of `while`. Tokymaker Blockly's `controls_repeat_ext` has a fixed iteration count. To simulate 'while stack not empty', run for a safe upper bound and gate the body with `if sp > 0`. Excess iterations are no-ops.").
- **Pseudocode:**
  ```
  controls_repeat_ext (TIMES = MAX_DEPTH):
    if (sp > 0):
      pop and process
  ```

### 1.9 State-machine boot (multi-boolean lifecycle)

- **Intent:** stage program startup so that connect / splash / run are clearly separated.
- **Blocks:** three booleans `Init_Bool`, `PreStart_bool`, `Start_bool`, gated `controls_if` ladder.
- **Canonical example:** [`tokyroomba/DEEP.md`](projects/robotics/tokyroomba/DEEP.md) §5 ("State-machine boot with three booleans (`Init_Bool → PreStart_bool → Start_bool`) gating sections of the loop"). Pattern is also visible in [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) where `isPause` plays the same role.
- **Pseudocode:**
  ```
  main_repeat:
    if !Init_Bool: do_init(); Init_Bool = TRUE; return
    if !PreStart_bool: show_splash(); if A_clicked(): PreStart_bool = TRUE
    if !Start_bool: connect_iot(); if iot_isconnected(): Start_bool = TRUE
    # actual game logic
  ```

---

## Section 2 — Data structures via static_array

Tokymaker exposes **ten** 16-element global static arrays accessible by dropdown ID 0..9 → A..G, X, Y, Z (see `block-dictionary.md` "Inferred Hardware Capabilities"). Plus one global 8×8 boolean matrix. Together these are the only built-in collections; everything below extends them.

### 2.1 Ring buffer (FIFO over a single static_array)

- **Intent:** snake body, projectile trail, recent-events buffer.
- **Blocks:** `static_array_set`, `static_array_get`, modulo arithmetic on a head/tail index.
- **Canonical example:** [`tokysnake/DEEP.md`](projects/games/tokysnake/DEEP.md) §5 ("Ring-buffer in `static_array`: head writes to `(tail+length) mod 16`; tail advances on move; length+1 on food").
- **Pseudocode:**
  ```
  on move:
    head = (head + 1) mod 16
    static_array_set(BODY, head, new_x)
  on food:
    length = length + 1
  on render: walk length cells from tail = (head - length + 16) mod 16
  ```
- **Variations:** chain a second array letter to extend past 16 segments (snake body in `tokysnake` is spread across multiple arrays — same family §1).
- **Footgun:** `static_array_set` indexing is masked via `(U8)(index-1)` — out-of-range indices silently wrap. Don't rely on wrap for correctness; chain a second array instead.

### 2.2 2-D grid (row-major flattened across arrays)

- **Intent:** tetris board, connect-4 board, brick wall.
- **Blocks:** `static_array_set/get` with computed index `row*W + col`.
- **Canonical examples:**
  - [`tokytetris/DEEP.md`](projects/games/tokytetris/DEEP.md) §5 ("`static_array` as 2-D grid — pack rows into successive 16-slot arrays; row-major addressing").
  - [`tokyconnect/DEEP.md`](projects/games/tokyconnect/DEEP.md) §5 ("Board state in `static_array`s — row-major packing across multiple arrays for boards >16 cells").
  - [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §5 ("Brick grid in a static array").
- **Pseudocode:**
  ```
  set(row, col, val): static_array_set(GRID, row*W + col, val)
  get(row, col): static_array_get(GRID, row*W + col)
  ```
- **Variations:** for grids > 16 cells, partition rows across A, B, C... by `array_id = row / rows_per_array`. The 10 × 16 = 160 cell cap is hard.

### 2.3 Object / particle pool (struct-of-arrays)

- **Intent:** N falling balls, N pipes, N asteroids, N projectiles — all with parallel x/y/vx/vy/active arrays.
- **Blocks:** one `static_array` per "field" of the struct.
- **Canonical examples:**
  - [`asteroids/DEEP.md`](projects/games/asteroids/DEEP.md) §5 ("Particle pool in firmware arrays — two parallel 16-element arrays act as struct-of-arrays storage").
  - [`tokybird/DEEP.md`](projects/games/tokybird/DEEP.md) §5 ("Object pool of N obstacles stored in a `static_array`, recycled when they scroll off-screen").
  - [`tokywars/DEEP.md`](projects/games/tokywars/DEEP.md) §5 ("Static-array pools for projectiles/enemies").
  - [`gamepad-ballgame/DEEP.md`](projects/games/gamepad-ballgame/DEEP.md) §5 (advanced variant with named ball-pool arrays).
  - [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §5.
- **Pseudocode:**
  ```
  setup:
    for i in 1..N: BALL_X[i] = -1; BALL_Y[i] = random(0..64)
  main_repeat per frame:
    for i in 1..N:
      BALL_Y[i] += speed
      if BALL_Y[i] > 64: BALL_Y[i] = 0; BALL_X[i] = random(0..128); score += 1
      draw_circle(BALL_X[i], BALL_Y[i])
  ```
- **Variations:** smaller-N variants inline three named variables (`ball1, ball2, ball3`) instead — see [`avoid-the-wall/DEEP.md`](projects/games/avoid-the-wall/DEEP.md) §5 "Fixed-pool obstacles". Switch to a `static_array` when N ≥ 5.

### 2.4 Palette / colour LUT

- **Intent:** map a position or step-index to an RGB triple without `if/else` cascades.
- **Blocks:** three parallel `static_array` (R, G, B), indexed by a single counter.
- **Canonical example:** [`led-strip-effects/DEEP.md`](projects/display/led-strip-effects/DEEP.md) §5 ("Parallel static_array palette — three `static_array` (R, G, B) act as a colour LUT indexed by position or by animation step"). Same shape in [`tokyhero/DEEP.md`](projects/games/tokyhero/DEEP.md) §5 ("Colour table in `static_array` — `setserialrgb(pin, i, R, G, B)` where R/G/B come from `static_array_get` keyed by note-type").
- **Pseudocode:**
  ```
  setup:
    for i in 1..N: R[i] = ...; G[i] = ...; B[i] = ...
  render:
    for i in 1..N: setserialrgb(STRIP, i, R[i], G[i], B[i])
  ```

### 2.5 Trajectory recording (teach-and-replay)

- **Intent:** capture a multi-axis servo motion, then replay it.
- **Blocks:** `static_array_set` during a capture phase, `static_array_get` during playback.
- **Canonical examples:**
  - [`tokypet/DEEP.md`](projects/robotics/tokypet/DEEP.md) §5 ("Static-array pre-baked trajectory — fill arrays in setup, play back via index in the hot loop").
  - [`aes-arm/DEEP.md`](projects/robotics/aes-arm/DEEP.md) §5 ("Teach-and-replay via dedicated variables (`positions`) or via static arrays (cf. `ottoky-arm/arccos`)").
  - [`ottoky-arm/DEEP.md`](projects/robotics/ottoky-arm/DEEP.md) §5 ("Static-array trajectory recording. `static_array_set(name, index, angle)` during a capture phase, `static_array_get` during playback — the canonical Tokymaker pattern for any sequenced multi-axis motion").
- **Pseudocode:**
  ```
  if recording:
    static_array_set(JOINT_A, frame_index, current_angle_A)
    static_array_set(JOINT_B, frame_index, current_angle_B)
    frame_index += 1
  if playing:
    outservo(S1, static_array_get(JOINT_A, frame_index))
    outservo(S2, static_array_get(JOINT_B, frame_index))
    frame_index = (frame_index + 1) mod CAPTURED_LEN
  ```

### 2.6 Pre-baked interpolation table (IK at setup, playback in tick)

- **Intent:** avoid running inverse kinematics in the hot loop — solve it once at boot, write joint angles into arrays, then walk the array.
- **Blocks:** IK math in `setup` (top-level `variables_set` chain calling helper procedures), `static_array_set` to store, `static_array_get` per tick.
- **Canonical example:** [`tokypet/DEEP.md`](projects/robotics/tokypet/DEEP.md) §3c "Pre-baked xy interpolation" — at setup, run the IK over a 16-point xy cycle and write the resulting joint angles into static arrays A (hip) and B (knee); at runtime, just walk the arrays.
- **Variations:** equivalent technique appears in [`tokyhero/DEEP.md`](projects/games/tokyhero/DEEP.md) (note-pattern table at boot, playback at runtime).

### 2.7 Note-event tables (parallel arrays for music)

- **Intent:** encode a song as parallel arrays of pitch / play-length / pause-length, then iterate.
- **Blocks:** three `static_array`s + `playnote` + `delayms` + `muteout`.
- **Canonical example:** [`tokyjukebox/DEEP.md`](projects/audio/tokyjukebox/DEEP.md) §5 ("Parallel static_array tables as a Blockly-friendly substitute for structs"; "Pitch encoding as `octave*12 + note` (BCD-style packing into a single integer)").
- **Pseudocode:**
  ```
  setup:
    PITCH[1] = encode(octave=4, note=C); LEN[1] = 8; PAUSE[1] = 2
    ...
  play:
    for i in 1..N:
      p = PITCH[i]; oct = p / 12; note = p mod 12
      playnote(OUT5, oct, note)
      delayms(LEN[i] * BEAT_MS)
      muteout(OUT5)
      delayms(PAUSE[i] * BEAT_MS)
  ```

### 2.8 Array-by-runtime-index dispatcher (workaround for dropdown-only array name)

- **Intent:** the `static_array_set/get` `name` field is a **dropdown** (literal 0..9), not a value socket. You cannot pass the array selector as a variable. Workaround: a procedure containing a flat `if/elif` chain over 10 cases.
- **Canonical example:** [`tokymodules-tutorials/DEEP.md`](projects/educational/tokymodules-tutorials/DEEP.md) §3a — `def_ReadFromArray` and `def_WriteToArray` with 10 `controls_if` cases.
- **Pseudocode:**
  ```
  procedure ReadFromArray():
    if Function_Var1 == 0: Function_Out1 = static_array_get(A, TempIndex)
    elif Function_Var1 == 1: Function_Out1 = static_array_get(B, TempIndex)
    ...
    elif Function_Var1 == 9: Function_Out1 = static_array_get(Z, TempIndex)
  ```
- **Footgun:** procedure call cost is per-tick — keep these procedures small. Don't try to nest one of these inside a tight inner loop; unroll the call site if you can.

### 2.9 Iterative recursion via parallel array stacks

- **Intent:** simulate a function call stack for recursive algorithms (fractals, tree walks, DFS).
- **Blocks:** parallel `static_array` slots (one per local variable), `sp` (stack pointer) variable, `controls_repeat_ext` outer bound.
- **Canonical example:** [`fractal/DEEP.md`](projects/art/fractal/DEEP.md) §6 ("Iterative recursion via stack — the canonical Tokymaker pattern for any tree traversal"; "Parallel `static_array` as struct of arrays — five arrays addressed by the same index together represent a single record").
- **Pseudocode:**
  ```
  push(x, y, dx, dy, depth):
    sp += 1
    X[sp] = x; Y[sp] = y; DX[sp] = dx; DY[sp] = dy; DEPTH[sp] = depth
  controls_repeat_ext MAX_ITERS:
    if sp > 0:
      pop
      if depth > 0: compute children; push two children
      else: draw line segment
  ```

### 2.10 Glyph table in global arrays + per-letter procedures

- **Intent:** render arbitrary fonts / logos when no custom-font block exists.
- **Blocks:** ~300 `static_array_set` to preload pixel coordinates in `init`, one `procedures_defnoreturn` per glyph that walks the tables.
- **Canonical example:** [`tokymaker-v2-demo/DEEP.md`](projects/educational/tokymaker-v2-demo/DEEP.md) §2 ("glyph table in global arrays + per-letter procedure decomposition. There is no custom-font block in Tokymaker. To draw arbitrary letterforms, the demo: in an `init` procedure, executes ~300 `static_array_set` calls to pre-load pixel-coordinate tables into the 10 global static arrays").
- **Footgun:** `array_setall` (the bulk-set block) has its Arduino generator commented out — see Section 13. Don't try to shortcut the 300 calls with `array_setall`.

### 2.11 Note on the dropdown-id mapping

| ID (in `<field name="name">N</field>`) | Letter |
|---|---|
| 0 | A |
| 1 | B |
| 2 | C |
| 3 | D |
| 4 | E |
| 5 | F |
| 6 | G |
| 7 | X |
| 8 | Y |
| 9 | Z |

Cited in [`asteroids/DEEP.md`](projects/games/asteroids/DEEP.md) §6: "Array IDs in the dropdown are 0..9 (A..G, X, Y, Z). `name=7` is X, `name=8` is Y."

---

## Section 3 — Display (OLED + matrix)

The OLED is 128×64 at I2C 0x3D; the matrix is 8×8 booleans, globally accessible. Both are double-buffered.

### 3.1 OLED canonical frame: clear → draw → flush

- **Intent:** the universal OLED rendering shape.
- **Blocks:** `clear_screen`, draw primitives (`screen_drawline`, `screen_drawcircle`, `screen_fillcircle`, `screen_drawPixel`, `print_screen`, `screen_setcursor`, `screen_settextsize`), `update_screen`.
- **Canonical example:** [`ottoky-eyes/DEEP.md`](projects/display/ottoky-eyes/DEEP.md) §5 ("Double-buffer flush: write all shapes, then `print_screen` + `update_screen` once. Doing per-shape flushes would drop FPS below usable"). Same shape in [`tokysnake/DEEP.md`](projects/games/tokysnake/DEEP.md), [`splash/DEEP.md`](projects/art/splash/DEEP.md), [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md).
- **Pseudocode:**
  ```
  clear_screen
    screen_setcursor(x, y); screen_settextsize(2); print_screen("Score: " + score)
    screen_drawcircle(r)
    screen_drawline(...)   # many primitives, all into the same buffer
  update_screen
  ```
- **Footgun (!!):** calling `update_screen` mid-frame causes tearing and tanks FPS. Always flush exactly once per frame.

### 3.2 8x8 sprite-table on the global matrix

- **Intent:** multi-frame animation on the 8×8 matrix using a 64-element (or `64*frames`-element) static array as ROM.
- **Blocks:** `static_array_set` to load sprite, `matrix_set_one(row, col, on)` indexed by `frame*64 + y*8 + x`.
- **Canonical example:** [`matrix-led-art/DEEP.md`](projects/display/matrix-led-art/DEEP.md) §5 ("Canonical 8x8 sprite table via 64-element `static_array` + nested loop. Multi-frame animation by stacking N frames in one array and indexing `frame*64 + y*8 + x`").
- **Pseudocode:**
  ```
  setup: SPRITE[1..64*frames] = pre-baked bits
  render(frame_idx):
    for y in 0..7:
      for x in 0..7:
        i = frame_idx*64 + y*8 + x
        matrix_set_one(y, x, SPRITE[i])
  ```

### 3.3 `matrix_set_all` for bulk clear / bulk fill

- **Intent:** clear or fill the matrix in one block rather than 64 `matrix_set_one` calls.
- **Blocks:** `matrix_set_all` (takes 64 booleans D00..D77 inline).
- **Canonical examples:** [`matrix-led-art/DEEP.md`](projects/display/matrix-led-art/DEEP.md) §5 ("`matrix_set_all` for clearing — much faster than looping 64 `matrix_set_one(_,_, 0)`"); [`gamepad-ballgame/DEEP.md`](projects/games/gamepad-ballgame/DEEP.md) §5 ("8x8 matrix as a sprite ROM: `matrix_set_all` paints a 64-cell sprite into the global matrix; `matrix_get(row, col)` walks it at render time"); [`iot-cortana/DEEP.md`](projects/iot/iot-cortana/DEEP.md) §5 ("Matrix-as-animation-buffer: `matrix_set_all` to load a face, then iterate with `controls_repeat_ext` + `matrix_get` to drive serial RGB").
- **Footgun:** the matrix state **persists between calls**. Omitting `matrix_set_all` before `matrix_get` reads stale state — cited in [`gamepad-ballgame/DEEP.md`](projects/games/gamepad-ballgame/DEEP.md) §7.

### 3.4 Composite eye = stacked fillcircles + pupil offset + blink-as-band-sweep

- **Intent:** expressive ottoky face on the OLED.
- **Blocks:** `screen_fillcircle` (sclera, then pupil with offset), `screen_drawline` band-sweep for blink.
- **Canonical example:** [`ottoky-eyes/DEEP.md`](projects/display/ottoky-eyes/DEEP.md) §5: "Composite eye = filled-circle stack: sclera fillcircle, then pupil fillcircle. Pupil tracking: pupil offset clamped to (sclera_r - pupil_r) so the pupil never escapes the eye. Blink as a band sweep: simpler than animating eyelid curves; visually adequate."
- **Pseudocode:**
  ```
  draw_eye(cx, cy, pupil_dx, pupil_dy, blink_height):
    screen_setcursor(cx, cy); screen_fillcircle(SCLERA_R)
    screen_setcursor(cx + clamp(pupil_dx, -PUPIL_LIMIT, PUPIL_LIMIT),
                     cy + clamp(pupil_dy, -PUPIL_LIMIT, PUPIL_LIMIT))
    screen_fillcircle(PUPIL_R)
    if blink_height > 0:
      screen_drawline(cx - SCLERA_R, cy, cx + SCLERA_R, cy)   # horizontal band
  ```

### 3.5 Scrolling OLED waveform (oscilloscope / heart-beat)

- **Intent:** continuously visualise a 1-D signal as a moving trace.
- **Blocks:** `screen_drawline` from previous (x, y) to current (x, y), column cursor with wrap, `timer_every` for sample cadence.
- **Canonical example:** [`plotter/DEEP.md`](projects/art/plotter/DEEP.md) §6 ("Column-cursor time-series plot — the universal pattern for live charts on small displays. Wrap-and-clear vs persistent — two valid persistence modes; choose based on whether you want history or just the latest window. `timer_every` for fixed sampling cadence — decouples sample rate from main-loop rate. `math_map` for axis scaling — input range → pixel range, often with inverted y so 'up' is 'high'. Line vs dot mode — `screen_drawline` between consecutive samples gives continuous curves; `screen_drawPixel` gives a discrete scatter").
- **Pseudocode:**
  ```
  main_repeat:
    if timer_every(SAMPLE_MS):
      y = math_map(read_input(IN1), 0, 100, 60, 0)   # invert: up = high
      screen_drawline(col-1, prev_y, col, y)
      prev_y = y
      col = (col + 1) mod 128
      if col == 0: clear_screen   # wrap-and-clear mode
    update_screen
  ```

### 3.6 Two-point line as a gauge

- **Intent:** show a metric as a moving needle / bar without filling.
- **Blocks:** `screen_drawline` from a fixed anchor to a moving endpoint computed via `math_map`.
- **Canonical example:** lovemeter pattern called out in the Phase 3 brief; appears in [`tug-of-war/DEEP.md`](projects/games/tug-of-war/DEEP.md) §5 in spirit ("Pixel-position-from-percent: `PositionX = math_map(score, 0..100, 0..128)`").

### 3.7 Per-letter / per-feature procedure decomposition

- **Intent:** scale a single-file program past 500 blocks without losing the ability to read it.
- **Canonical example:** [`tokymaker-v2-demo/DEEP.md`](projects/educational/tokymaker-v2-demo/DEEP.md) §2 (one procedure per letter); [`splash/DEEP.md`](projects/art/splash/DEEP.md) §6 ("Procedural decomposition of animation phases — each phase = one `procedures_defnoreturn`. Makes the workspace navigable"); [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §5 (24 procedures); [`tokypong/DEEP.md`](projects/games/tokypong/DEEP.md) §5 (41 procedures).
- **Rule:** if `main_repeat` body exceeds ~30 blocks, extract concerns into procedures and let `main_repeat` be a thin list of `procedures_callnoreturn`.

---

## Section 4 — NeoPixel strips

NeoPixel strips live on OUT1..OUT4 (≤ 256 LEDs each, helper `addSerialRgb(pin, ledNum)`). Pin 18 has a single on-head NeoPixel — used as a status LED in nearly every game family in the corpus.

### 4.1 The `setserialrgb` auto-flush footgun (!! the #1 NeoPixel trap)

- **Intent:** understand when colours appear on the strip.
- **Default behaviour:** `setserialrgb(pin, i, r, g, b)` auto-flushes by default — every set call pushes the buffer to the strip immediately. Fine for slow animations, terrible for whole-strip updates.
- **What flips it:** calling `updateserialrgb(pin)` **once** in the program switches the strip into manual-flush mode permanently. From then on, every `setserialrgb` requires an explicit `updateserialrgb` to appear.
- **Canonical example:** [`hypercube/DEEP.md`](projects/display/hypercube/DEEP.md) §5 ("Buffer-then-flush — every LED is written into the buffer first; `updateserialrgb` runs once per frame. This is the correct pattern; calling `updateserialrgb` mid-loop would cause tearing and slow the frame rate dramatically"); [`led-strip-effects/DEEP.md`](projects/display/led-strip-effects/DEEP.md) §5 ("Buffer-then-flush — universal: write every LED first, call `updateserialrgb` once"); footgun cited in [`gamepad-ballgame/DEEP.md`](projects/games/gamepad-ballgame/DEEP.md) §7 ("Adding `updateserialrgb` anywhere flips `serialRgbSetUpdateMode(0)` and requires explicit `updateserialrgb` after every `setserialrgb` — cascade-breaks all four files' LED code"), [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §7, and [`tokyxmas-greeting/DEEP.md`](projects/art/tokyxmas-greeting/DEEP.md) §6.
- **Rule of thumb:** decide up front. Either:
  - **Never call `updateserialrgb`** → every `setserialrgb` flushes; OK for status pixel + low-rate effects.
  - **Always call `updateserialrgb` once per frame** → write all N LEDs, then one flush at end. Use this for smooth rainbow / gradient / per-frame animation.

### 4.2 NeoPixel-as-status-LED on pin 18

- **Intent:** the on-head single LED as a heartbeat / state indicator.
- **Blocks:** `setserialrgb(pin=18, index=1, r, g, b)` and `clrserialrgb(18)`.
- **Canonical example:** near-universal — see [`avoid-the-wall/DEEP.md`](projects/games/avoid-the-wall/DEEP.md) §5 ("NeoPixel-as-status: pin 18 single LED literally indicates 'alive' — `setserialrgb` while running, `clrserialrgb` on death"); [`tokysnake/DEEP.md`](projects/games/tokysnake/DEEP.md), [`tokywars/DEEP.md`](projects/games/tokywars/DEEP.md), [`tokymole/DEEP.md`](projects/games/tokymole/DEEP.md), [`tokybird/DEEP.md`](projects/games/tokybird/DEEP.md), [`tug-of-war/DEEP.md`](projects/games/tug-of-war/DEEP.md) §5 ("NeoPixel mirror of game state").
- **Convention:** index 1 (1-based), pin 18, called every frame or on state change.

### 4.3 HSV rainbow sweep

- **Intent:** every LED gets a hue derived from `(offset + index) mod 360`, sweeping over time.
- **Blocks:** `math_arithmetic` + `setserialrgb` inside `controls_repeat_ext`.
- **Canonical example:** [`led-strip-effects/DEEP.md`](projects/display/led-strip-effects/DEEP.md) §5 ("HSV rainbow sweep — hue offset rotated per frame, per-LED hue derived from offset + index").

### 4.4 Lerp gradient between two RGB endpoints

- **Intent:** static two-colour bar.
- **Canonical example:** [`led-strip-effects/DEEP.md`](projects/display/led-strip-effects/DEEP.md) §5 ("Lerp gradient — once-only computation, no animation").
- **Pseudocode:** `r = r1 + (r2 - r1) * i / N` etc., then `setserialrgb`.

### 4.5 Phase-shifted multi-sin synthesis with intensity scaler

- **Intent:** trippy never-repeating colour wave (a "hypercube" effect).
- **Blocks:** `math_single SIN` × 3 (one per channel, different phases), `math_arithmetic` for scaler, `setserialrgb`.
- **Canonical example:** [`hypercube/DEEP.md`](projects/display/hypercube/DEEP.md) §5: "Phase-shifted multi-sin synthesis — three sins with different phases drive R, G, B independently. Spatial frequency via `gap` — multiplying `i * gap` inside the sin makes the wave move along the strip; `speed` makes it move in time. Together they yield a travelling wave. Global dimmer via `intensity global` — multiplied into every channel."

### 4.6 Clap-debounced effect state-machine

- **Intent:** trigger a new effect on a microphone clap, ignoring multi-sample chatter.
- **Blocks:** `read_input(IN_mic)` thresholded, plus an `armed` boolean.
- **Canonical example:** [`led-strip-effects/DEEP.md`](projects/display/led-strip-effects/DEEP.md) §5 ("Clap-debounced state advance — armed/disarmed flag prevents a single sound spike from registering multiple times").
- **Pseudocode:**
  ```
  if read_input(IN_mic) > clap_threshold:
    if armed:
      mode = (mode + 1) mod N_EFFECTS
      armed = FALSE
  else:
    armed = TRUE
  ```

### 4.7 Sound-bar equalizer (level indicator)

- **Intent:** light the first `level` LEDs of a strip as a bar graph.
- **Canonical example:** [`led-strip-effects/DEEP.md`](projects/display/led-strip-effects/DEEP.md) §5 ("Bar-graph level indicator — clear all, then light up the first `level` LEDs").

### 4.8 NeoPixel as 1-D playfield

- **Intent:** the LED strip becomes the game board; indices represent positions in time.
- **Canonical example:** [`tokyhero/DEEP.md`](projects/games/tokyhero/DEEP.md) §5 ("NeoPixel as 1-D playfield — strip indices animate by per-tick shift").

### 4.9 NeoPixel grid (multiple strips as a 2-D field)

- **Intent:** wider playfield than the 8×8 matrix.
- **Canonical example:** [`tokysnake/DEEP.md`](projects/games/tokysnake/DEEP.md) §5 ("NeoPixel-strip-grid: three parallel strips on consecutive OUT pins, addressed by precomputed `index` (1..N) from logical (x, y)").

---

## Section 5 — Audio

Tokymaker has two tone primitives: `playnote(pin, octave, note)` (musical) and `playtone(pin, hz)` (raw frequency). Both must be paired with `muteout(pin)` to silence — `muteout` is the documented "silence" call even though the Arduino generator routes it through an `outTone(pin, 0)` workaround (see Section 13).

### 5.1 `playnote(pin, octave, note)` + `delayms(duration)` — blocking note

- **Intent:** a clearly-bounded musical note.
- **Canonical examples:**
  - "songstarwars" / [`tokyjukebox/DEEP.md`](projects/audio/tokyjukebox/DEEP.md) §5 (parallel-array engine).
  - [`tokyxmas-greeting/DEEP.md`](projects/art/tokyxmas-greeting/DEEP.md) §5 ("Blocking `playnote`-driven timing — the carol itself paces the animation; visual updates happen between notes").
- **Pseudocode:**
  ```
  playnote(OUT5, octave, note)
  delayms(BEAT_MS)
  muteout(OUT5)
  delayms(GAP_MS)
  ```

### 5.2 `playnote` + `muteout` for brief clicks (no delay between)

- **Intent:** a one-tick chirp; duration is implicitly the `main_repeat` interval between the two blocks.
- **Canonical example:** [`tokybird/DEEP.md`](projects/games/tokybird/DEEP.md) §5 ("`playnote` + `muteout` for short clicks — duration = time between the two blocks (~ one tick)").
- **Pseudocode:**
  ```
  on flap:
    playnote(OUT5, 5, C)
    muteout(OUT5)        # next line — chirp lasts one main_repeat tick (~50 ms)
  ```

### 5.3 `playtone` + `delayms` + `muteout` (the canonical pattern)

- **Intent:** raw frequency tone with explicit duration, working around the generator's `muteout` → `outTone(pin,0)` workaround.
- **Canonical example:** [`tug-of-war/DEEP.md`](projects/games/tug-of-war/DEEP.md) §5 ("Note-then-mute idiom: every `playnote` is followed by `delayms(50)` + `muteout`. This is the canonical Tokymaker pattern to avoid the tone-0 bug and produce a clearly-bounded click instead of a continuous tone"); [`gamepad-ballgame/DEEP.md`](projects/games/gamepad-ballgame/DEEP.md) §5.
- **Footgun (!!):** `muteout` emits `outTone(pin, 0)` (generator workaround documented in `block-dictionary.md`) — it silences the speaker but is not a "stop" call. Skipping `muteout` after `playtone` leaves a tone stuck. Cited in [`gamepad-ballgame/DEEP.md`](projects/games/gamepad-ballgame/DEEP.md) §7 and [`tokybird/DEEP.md`](projects/games/tokybird/DEEP.md) §6.

### 5.4 Note-list parallel-array engine (jukebox)

- **Intent:** a song = three parallel `static_array`s (pitch / play-length / pause-length); a single iterator plays them back.
- **Canonical example:** [`tokyjukebox/DEEP.md`](projects/audio/tokyjukebox/DEEP.md) §5 — "Parallel static_array tables as a Blockly-friendly substitute for structs. Pitch encoding as `octave*12 + note` (BCD-style packing into a single integer)."
- See Section 2.7 above.

### 5.5 Pitch → Hz lookup module

- **Intent:** convert a (octave, note) tuple to a Hz value when you need `playtone` rather than `playnote`.
- **Canonical example:** [`sound-frequencies-module/DEEP.md`](projects/educational/sound-frequencies-module/DEEP.md) §5 ("`Sound_GetFreq` / `Sound_InterpretValues` — module convention with `Function_Var1/2/3` inputs and `Function_Out1` result"). The name "frequencies" is misleading — this is a **lookup table**, not an FFT.

### 5.6 Audio-time as master clock

- **Intent:** in a music-driven program, the playback of notes is itself the frame clock.
- **Canonical example:** [`tokyxmas-greeting/DEEP.md`](projects/art/tokyxmas-greeting/DEEP.md) §5 ("Blocking `playnote`-driven timing — the carol itself paces the animation").

### 5.7 `playnote` sequences as tunes (short procedures)

- **Intent:** a "hit" / "miss" / "level-up" jingle = 3–5 `playnote` blocks back-to-back inside a procedure.
- **Canonical example:** [`tokymole/DEEP.md`](projects/games/tokymole/DEEP.md) §5 ("`playnote` sequences as tunes — procedures that emit 3–5 `playnote` blocks back-to-back for hit/miss feedback").

---

## Section 6 — Input

### 6.1 Onboard buttons A / B

- **Blocks:** `isbuttonclicked(0)` / `isbuttonpressing(0)` for A; `isbuttonclicked(1)` / `isbuttonpressing(1)` for B.
- **Canonical examples:** [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §4 (A/B for pause and launch), [`gamepad-ballgame/DEEP.md`](projects/games/gamepad-ballgame/DEEP.md) (`game-buttons.xml` variant).

### 6.2 Touchpads TP1 / TP2 / TP3

- **Blocks:** `istouchclicked(12 / 14 / 13)` and `istouchpressing(...)`.
- **Canonical examples:** [`tokysnake/DEEP.md`](projects/games/tokysnake/DEEP.md) (TP1 reset); [`tokymaker-v2-demo`](projects/educational/tokymaker-v2-demo/) (TP combos).
- **Pin map (from `block-dictionary.md`):** TP1=12, TP2=14, TP3=13.

### 6.3 Analog inputs IN1..IN5

- **Blocks:** `read_input(IN_n)` returns 0..100. `math_mapinput(IN_n, lo, hi)` rescales.
- **Canonical examples:** [`tokytetris/DEEP.md`](projects/games/tokytetris/DEEP.md) (5-input multi-axis); [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) (IN1 paddle); [`plotter/DEEP.md`](projects/art/plotter/DEEP.md) (axis scaling).
- **Pin map:** IN1=34, IN2=33, IN3=32, IN4=39, IN5=35, SONAR=201 (virtual).

### 6.4 BLE Gamepad (6 buttons + 2 sliders)

- **Blocks:** `isGamepadButtonClicked` / `isGamepadButtonPressing` (A=0, B=1, UP=2, DOWN=3, LEFT=4, RIGHT=5); `GamepadSliderInput(0 or 1)` 0..100.
- **Canonical examples:**
  - [`ottoky-control-gamepad/DEEP.md`](projects/controllers/ottoky-control-gamepad/DEEP.md) §5 ("Slider → servo pass-through without `math_mapinput` (raw 0..100)").
  - [`tokybot-merchandising/DEEP.md`](projects/robotics/tokybot-merchandising/DEEP.md) §5 ("BLE sliders as analog joystick channels: `GamepadSliderInput` returns 0..100 just like an analog input; `math_mapinput` re-centers it").
  - [`tokytank/DEEP.md`](projects/robotics/tokytank/DEEP.md) §5.
  - [`ottoky-walker/DEEP.md`](projects/robotics/ottoky-walker/DEEP.md) §5 ("Touch/gamepad event dispatch — `isTouchClicked` / `isGamepadButtonPressing` chains directly inside `main_repeat`").

### 6.5 WebApp typed bridge (and the AI-Agent live-control surface)

- **Blocks:** `webApp_send`, `webApp_receive`. These are the *only* two
  user-facing Blockly blocks for this bridge — symbols like
  `webApp_setNotifyHandle` / `webApp_Notify` / `webApp_onReceive` are
  **firmware C functions**, not block IDs (verified: validated-facts.md
  §"Blockly blocks").
- **Wire protocol:** Profile B (BLE service `0x00EE`, characteristic
  `0xEE01`); funcId `0x81` browser→device `[slotId, value]` reusing the
  gamepad-slider firmware path; funcId `0x83` device→browser sensor
  frames. Profile A (`0x00FF/0xFF01`) is legacy text-JSON and not used by
  the modern webapp/agent — see §13.19.
- **Constraint:** max **3** receive vars (`REMOTE_SLIDER_NUM = 3`), range
  0..255 ints only; **slots are shared with the BLE gamepad sliders AND
  the in-browser AI-Agent** — all three clients write the same 3
  registers (see `block-dictionary.md` and `agent-architecture.md` §4).
- **Authoring contract:** see Section 15 for the LLM-controllable program
  contract; the AI-Agent reads/writes exactly the names declared in
  `webApp_send` / `webApp_receive` blocks.
- **Canonical example:** mentioned across [`tokybot-merchandising/DEEP.md`](projects/robotics/tokybot-merchandising/DEEP.md) and [`gamepad-ballgame/DEEP.md`](projects/games/gamepad-ballgame/DEEP.md) §7 ("Wiring real gamepad blocks requires the BLE channel; `webApp_receive` shares the same channels (max 3 receive vars total, ints 0..255)").

### 6.6 Ultrasonic (SONAR)

- **Block:** `ultrasonic_read()` returns 0..200 (cm). Also `math_mapinput` with `input_number=SONAR` rescales.
- **Setup side-effect:** injects `setHeadPort(0)`.
- **Canonical examples:** [`tokyroomba/DEEP.md`](projects/robotics/tokyroomba/DEEP.md), [`aes-arm/DEEP.md`](projects/robotics/aes-arm/DEEP.md) §5 ("Ultrasonic-gated actuation: `if (ultrasonic_read() < D) { sequence }`").
- **Footgun (!!):** **mutually exclusive with Pixy** (Pixy sets `setHeadPort(1)`). Cited in `block-dictionary.md` "Pin Map" and [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §7.

### 6.7 Map-input-then-combine

- **Intent:** join two analog inputs to drive a single output.
- **Canonical example:** lovemeter (cited in Phase 3 brief); analogous join across [`tug-of-war/DEEP.md`](projects/games/tug-of-war/DEEP.md) §5 ("Input-layer swap: identical engine, two input adapters").

### 6.8 Edge-trigger vs level-trigger (rule of thumb)

See Section 1.4 for the canonical write-up.

### 6.9 Analog-as-selector (thresholded into a small integer range)

- **Intent:** an analog dial becomes a 1..N column selector without `math_map`.
- **Canonical example:** [`tokyconnect/DEEP.md`](projects/games/tokyconnect/DEEP.md) §5 ("Analog-as-selector — `read_input` thresholded to a small integer range (1..N) without `math_map`").
- **Pseudocode:**
  ```
  v = read_input(IN1)
  if v < 14: col = 1
  elif v < 28: col = 2
  ...
  elif v < 100: col = 7
  ```

---

## Section 7 — Actuators

### 7.1 `output` (PWM) — value < 60 = idle

- **Intent:** drive a generic actuator (LED brightness, motor speed, vibration). Value range 0..100.
- **Block:** `output(pin, value)`.
- **Footgun (!!):** **value < 60 is the "idle" threshold for servo neutral and dotDrv motor stop.** The motor shield treats `output(60..63, value)` as a motor command with sign in `outputState`. Cited in `block-dictionary.md` and reproduced across robotics families.

### 7.2 `outservo` for standard servos

- **Intent:** position a standard servo at an angle 0..180.
- **Block:** `outservo(pin, angle)`.
- **Canonical examples:** [`ottoky-walker/DEEP.md`](projects/robotics/ottoky-walker/DEEP.md) §5 ("Hand-coded gait via `outservo` + `delayms` — dominant pattern"), [`ottoky-arm/DEEP.md`](projects/robotics/ottoky-arm/DEEP.md), [`aes-arm/DEEP.md`](projects/robotics/aes-arm/DEEP.md).

### 7.3 Continuous-rotation servo (90° = stop)

- **Intent:** use a continuous-rotation servo as a wheel motor without a motor shield.
- **Block:** `outservo(pin, angle)` where 90 = stop, < 90 = reverse, > 90 = forward.
- **Canonical examples:**
  - [`tokybot-merchandising/DEEP.md`](projects/robotics/tokybot-merchandising/DEEP.md) §5 ("Continuous-rotation servo as a wheel motor: 0..180° = speed/direction, 90° = stop. Avoids the need for the dotDrv shield for simple 2-wheel bots").
  - [`tokyroomba/DEEP.md`](projects/robotics/tokyroomba/DEEP.md) §5 ("Continuous-rotation servos as drive motors via 0/90/180 angle = full-CCW/stop/full-CW").
  - [`tokytank/DEEP.md`](projects/robotics/tokytank/DEEP.md) §5 (same idea, but on dotDrv).

### 7.4 Direction-precedes-speed (dotDrv motors)

- **Intent:** dotDrv motor needs direction set before speed write.
- **Blocks:** `outputState(pin, dir)` then `output(pin, value)`.
- **Canonical example:** referenced in the stepper-motor / dotDrv documentation across [`grua/DEEP.md`](projects/robotics/grua/DEEP.md) §5 ("Differential pivot turn via direction-state + power 0/60") and the dotDrv abstractions noted in [`ottoky-walker/DEEP.md`](projects/robotics/ottoky-walker/DEEP.md) §5 ("dotDrv shield abstraction — pins 60..63 (motors) and 60..67 (servos) all share the same OUT5 attachment; `dotdrv_init` is the gate").

### 7.5 EMA filter + soft-start servo ramp

- **Intent:** jerk-free servo motion from a noisy analog source.
- **Blocks:** persistent EMA variable, `math_arithmetic`, `math_map`, `outservo`.
- **Canonical example:** [`ottoky-face-servo/DEEP.md`](projects/robotics/ottoky-face-servo/DEEP.md) §5 ("EMA filter implemented in Blockly math — there is no native filter block in Tokymaker; this pattern shows the canonical implementation with `math_arithmetic` and two persistent variables. Choose `alpha = 0.1..0.2` for heavy smoothing, `0.3..0.5` for fast response. Soft-start linear ramp — `math_map(repeat_counter, 1, N, park, target)` is a one-line interpolation").
- **Pseudocode:**
  ```
  raw = read_input(IN1)
  filtered = filtered + alpha * (raw - filtered)
  if repeat_counter < SOFTSTART_TICKS:
    target = math_map(repeat_counter, 1, SOFTSTART_TICKS, park, filtered)
  else:
    target = filtered
  outservo(S1, math_map(target, 0, 100, 0, 180))
  ```

### 7.6 Auto-clamp before write

- **Intent:** keep servo angles inside the legal 0..180 (or trim) range.
- **Canonical example:** [`pid-exercise/DEEP.md`](projects/educational/pid-exercise/DEEP.md) §2 ("The angle is clamped with `if angle > 180: angle = 180 / if angle < 0: angle = 0` between the PID update and the servo write").
- **Pseudocode:**
  ```
  if angle > 180: angle = 180
  if angle < 0: angle = 0
  outservo(pin, angle)
  ```

### 7.7 Change-detector latch on slider input

- **Intent:** avoid servo chatter from analog noise; only fire on a meaningful change.
- **Canonical example:** [`tokytank/DEEP.md`](projects/robotics/tokytank/DEEP.md) §5 ("Change-detector latch on slider input (`prev_*` compared to `current`) — common idiom when you don't want servo chatter from analog noise").

---

## Section 8 — Robotics & control loops

### 8.1 Direct-servo gait (hand-coded `outservo` + `delayms`)

- **Intent:** explicit step phrases for Ottoky's biped walk.
- **Canonical example:** [`ottoky-walker/DEEP.md`](projects/robotics/ottoky-walker/DEEP.md) §5: "Hand-coded gait via `outservo` + `delayms` — dominant pattern; teaches the gait but bypasses the firmware Ottoky helpers entirely. Phase-pair stepping — each `controls_repeat_ext` iteration writes two `outservo` quadruples, advancing the biped one step. Angles are 70..110 to stay within trim."
- **Note:** the high-level `ottoky_init` + `ottoky_move` API is **only used in one of 20 walker files** in the corpus — the hand-coded gait dominates.
- **Pseudocode:**
  ```
  controls_repeat_ext (TIMES = steps):
    outservo(LK, 80); outservo(RK, 100); outservo(LF, 90); outservo(RF, 90)
    delayms(120)
    outservo(LK, 100); outservo(RK, 80); outservo(LF, 90); outservo(RF, 90)
    delayms(120)
  ```

### 8.2 Differential drive button-elseif teleop

- **Intent:** classic forward / back / left / right / stop with gamepad presses.
- **Canonical examples:**
  - [`tokytank/DEEP.md`](projects/robotics/tokytank/DEEP.md) §5 ("Single elseif chain with explicit else as a stop fallback").
  - "metal-body-remote-robot" / "space-camp-rover" — same shape per the Phase 3 brief.
- **Pseudocode:**
  ```
  if isGamepadButtonPressing(UP):    drive(forward)
  elif isGamepadButtonPressing(DOWN): drive(backward)
  elif isGamepadButtonPressing(LEFT): drive(spinL)
  elif isGamepadButtonPressing(RIGHT):drive(spinR)
  else:                               drive(stop)
  ```

### 8.3 Slider → servo proportional

- **Intent:** continuous mapping of a BLE slider to a servo angle.
- **Canonical example:** [`grua/DEEP.md`](projects/robotics/grua/DEEP.md) §5 ("dotDrv proportional servo from slider (`mapFloat(getSlider(...))`). Inverted slider range for intuitive vertical mapping").

### 8.4 Differential-drive math (mix forward + turn)

- **Intent:** combine a "forward" magnitude and a "turn" magnitude into left/right wheel commands.
- **Canonical example:** [`tokybot-merchandising/DEEP.md`](projects/robotics/tokybot-merchandising/DEEP.md) §5 ("Differential drive math: `left = base + forward + turn`, `right = base + forward - turn`, then clamp to 0..180").

### 8.5 Kp-only proportional line follower

- **Intent:** the simplest closed-loop motion control — error in, two-wheel speed out.
- **Canonical example:** [`linefollower/DEEP.md`](projects/vision/linefollower/DEEP.md) §5 ("Identical proportional differential-drive across modalities. Sensor-agnostic error: IR threshold-encoded vs Pixy line-vector midpoint, both yielding a signed `error`").
- **Pseudocode:**
  ```
  leftWheel  = base_speed - Kp * error
  rightWheel = base_speed + Kp * error
  outservo(L, leftWheel); outservo(R, rightWheel)
  ```

### 8.6 Full PID (P+I+D)

- **Intent:** smooth tracking when proportional alone overshoots or oscillates.
- **Canonical examples:**
  - [`pid-exercise/DEEP.md`](projects/educational/pid-exercise/DEEP.md) §2 — the full idiom in Blockly with `Pixy_X_prev` history.
  - [`tokypixy-tankhunter/DEEP.md`](projects/vision/tokypixy-tankhunter/DEEP.md) §5 ("Twin-pipeline command surface (`*`, `*_Prev`, `*_Target`) for stable PID updates").
  - [`chasing-ball/DEEP.md`](projects/vision/chasing-ball/DEEP.md) §5 ("Three error histories (proportional, integral via `math_change`, derivative via 'prev - current')").
- **Pseudocode (from `pid-exercise/DEEP.md` §2):**
  ```
  measured  = pixy_getblockattr(1, 10)        # X
  error     = setpoint - measured             # setpoint = 0.5 (frame center)
  sum_error += error
  rate_error = error - error_prev
  output_delta = Kp*error + Ki*sum_error + Kd*rate_error
  math_change(servo_angle, output_delta)
  clamp servo_angle to [0, 180]
  outservo(pin, servo_angle)
  error_prev = error                          # implicit via Pixy_X_prev = Pixy_X
  ```
- **Tuning notes (from `pid-exercise/DEEP.md` §2):**
  - Pan: Kp=15, Ki=0.1, Kd=0.1.
  - Tilt: Kp=-10, Ki=-0.5, Kd=-0.1 (negative because Y grows downward in Pixy but the servo angle grows upward).

### 8.7 Detection-gated control update

- **Intent:** only update the PID when the target is actually visible.
- **Canonical example:** [`chasing-ball/DEEP.md`](projects/vision/chasing-ball/DEEP.md) §5 ("Single-signature guard with `pixy_ishasblockkind` before any `pixy_getblockattr` to avoid stale reads when target leaves frame").

### 8.8 State-machine boot with OLED splash + NeoPixel breathing

- **Intent:** show "Connect..." → "GO!" while waiting for IoT or hardware init.
- **Canonical example:** [`tokyroomba/DEEP.md`](projects/robotics/tokyroomba/DEEP.md) §5 ("State-machine boot with three booleans... Sinusoidal LED breathing using `math_single SIN` over `repeat_counter`. OLED splash + redraw as a two-frame UI ('TokyRoomba / Connect…' → 'TokyRoomba / GO!')").

### 8.9 Pre-recorded animation procedures (booth / demo loops)

- **Intent:** each gamepad button triggers a canned `outservo`+`delayms` sequence.
- **Canonical example:** [`tokybot-merchandising/DEEP.md`](projects/robotics/tokybot-merchandising/DEEP.md) §5 ("Pre-recorded animation procedures — each gamepad button is wired to a small `controls_repeat_ext` of `outservo`+`delayms` pairs. Cheap and demo-friendly").

### 8.10 MQTT feed as duration (vs setpoint)

- **Intent:** a remote IoT command is a duration of motion, not a continuous setpoint.
- **Canonical example:** [`telepresence-robot/DEEP.md`](projects/robotics/telepresence-robot/DEEP.md) §5 ("MQTT feed as duration: a numeric MQTT integer interpreted as ms-of-motion rather than a setpoint. Timer-gated polling: feeds re-read every 2 s, applied as a one-shot pulse train").

### 8.11 Asymmetric drift compensation

- **Intent:** real motors aren't identical — add a small constant to one side.
- **Canonical example:** [`telepresence-robot/DEEP.md`](projects/robotics/telepresence-robot/DEEP.md) §5 ("Asymmetric drift compensation: `speed+6` on one motor for going straight").

### 8.12 Phase-offset legs (quadruped gait)

- **Intent:** drive four legs from one parametric foot-tip curve, offset by 0, π/2, π, 3π/2.
- **Canonical example:** [`tokypet/DEEP.md`](projects/robotics/tokypet/DEEP.md) §3b/§5 ("Phase-offset legs — four legs trace the same xy curve with phase offsets (0°, 90°, 180°, 270°) for a wave or trot gait").

### 8.13 Inverse kinematics with stock math

- **Intent:** no `atan2` block — emulate via `atan` plus sign reasoning, scale radians→degrees with `× 57.2958`.
- **Canonical example:** [`ottoky-arm/DEEP.md`](projects/robotics/ottoky-arm/DEEP.md) §5 ("Inverse kinematics with stock math blocks. No `Math.atan2` block exists in Tokymaker; arccos + sign reasoning emulates it. The constant `180/π` is hard-coded as `57.2958`"); [`tokypet/DEEP.md`](projects/robotics/tokypet/DEEP.md) §5.

### 8.14 Pot-tunable parameters (live demo tuning)

- **Intent:** route an `IN_n` knob into amplitude/frequency parameters so you can demo-tune at runtime.
- **Canonical example:** [`tokypet/DEEP.md`](projects/robotics/tokypet/DEEP.md) §5 ("Pot-tunable parameters — amplitude_x, amplitude_y, stride frequency all sourced from `read_input` mapped via `math_map`").

### 8.15 dotDrv ID convention (60..67)

- **Intent:** the motor shield encodes M1..M4 as 60..63 and S1..S8 as 60..67 — all on OUT5 (pin 27).
- **Init:** `dotdrv_init(...)` is the gate; emit it once in setup even if active servos are not on the shield (defensive practice — [`ottoky-arm/DEEP.md`](projects/robotics/ottoky-arm/DEEP.md) §5).
- **Footgun (!!):** **M1..M4 (60..63) and S1..S4 (60..63) overlap.** `output(60, ...)` (motor) and `outservo(60, ...)` (servo) target the same physical port via different APIs. See Section 13.

---

## Section 9 — Vision (Pixy2)

Pixy2 lives on the head port (I2C addr 0x50 + addrLast, default 0x54). Two modes only in the corpus: **0 = CCC (colour blocks)** and **1 = line**. The `pixy_changemode` block is never used in the entire corpus — set the mode at `pixy_init` and live with it.

### 9.1 Init-once / update-each-tick / read-attrs cadence

- **Canonical example:** [`camera-cccc/DEEP.md`](projects/vision/camera-cccc/DEEP.md) §5 ("The canonical 'init once, update each tick, then read attrs' cadence"); [`camera-line-leo/DEEP.md`](projects/vision/camera-line-leo/DEEP.md) §5.
- **Pseudocode:**
  ```
  setup: pixy_init(mode=0, addrLast=4)
  main_repeat:
    pixy_updateblocks
    if pixy_ishasblockkind(packed_sig):
      x = pixy_getblockattr(1, 10)
      y = pixy_getblockattr(1, 11)
      use(x, y)
  ```

### 9.2 Block-attribute code reference (attr field in `pixy_getblockattr`)

| Code | Meaning |
|---|---|
| 0 | signature |
| 1 | angle |
| 2 | id |
| 10 | x (centroid) |
| 11 | y (centroid) |
| 12 | width — **also distance proxy** |
| 13 | height |

Cited in [`camera-cccc/DEEP.md`](projects/vision/camera-cccc/DEEP.md) §5 and [`tokypixy-tankhunter/DEEP.md`](projects/vision/tokypixy-tankhunter/DEEP.md) §5 ("Block-width-as-distance proxy (attr 12)").

### 9.3 Line attributes (for mode=1)

| Code | Meaning |
|---|---|
| 0 | index |
| 10 | x0 |
| 11 | y0 |
| 12 | x1 |
| 13 | y1 |

Cited in [`camera-line-leo/DEEP.md`](projects/vision/camera-line-leo/DEEP.md) §5.

### 9.4 Octal-packed signature filter

- **Intent:** `pixy_ishasblockkind` accepts a packed octal number for "any of these signatures matched" filtering.
- **Canonical example:** [`camera-cccc/DEEP.md`](projects/vision/camera-cccc/DEEP.md) §5 ("Octal-packed signature filter via `pixy_ishasblockkind`"). Only **signature 1** is used anywhere in the corpus — train it as your default.

### 9.5 Barcode → intersection routing

- **Intent:** Pixy can detect tiny barcodes at line intersections; `pixy_setnextturn` tells the Pixy firmware which exit to take.
- **Canonical examples:** [`linefollower/DEEP.md`](projects/vision/linefollower/DEEP.md) §5 ("Pixy as both perception and intersection-routing co-processor (`pixy_setnextturn` from barcode)"); [`self-driving-porche/DEEP.md`](projects/vision/self-driving-porche/DEEP.md) §5 ("Pixy-as-coprocessor: intersection path selection lives in camera firmware, not in Blockly. The user code only labels which exit to prefer").
- **Pseudocode:**
  ```
  bc = pixy_getlinebarcode
  if bc == 1: pixy_setnextturn(-90)
  elif bc == 2: pixy_setnextturn(0)
  elif bc == 3: pixy_setnextturn(90)
  ```

### 9.6 Setpoint-as-frame-center

- **Intent:** normalize the error so the controller works regardless of resolution.
- **Canonical example:** [`pid-exercise/DEEP.md`](projects/educational/pid-exercise/DEEP.md) §2 ("`error = setpoint - measured` where `setpoint = 0.5` (frame center)").

### 9.7 OLED debug line vector

- **Intent:** draw the live Pixy line vector on the OLED to see whether perception or control is broken.
- **Canonical example:** [`camera-line-leo/DEEP.md`](projects/vision/camera-line-leo/DEEP.md) §5 ("Drawing the live line vector to the OLED is a powerful debug trick"); [`self-driving-porche/DEEP.md`](projects/vision/self-driving-porche/DEEP.md) §5.

### 9.8 Mode machine layered on top of perception (acquired / lost / search)

- **Canonical example:** [`tokypixy-tankhunter/DEEP.md`](projects/vision/tokypixy-tankhunter/DEEP.md) §5 ("Mode machine layered on top of perception (acquired vs lost vs search). Adaptive lamp/brightness keyed off mode").

### 9.9 Head-port mutex

- **Footgun (!!):** **Pixy and sonar cannot coexist** — they share the head port. `pixy_init` sets `setHeadPort(1)`; `ultrasonic_read` / SONAR `math_mapinput` sets `setHeadPort(0)`. Whichever runs last wins. Cited in `block-dictionary.md` and reproduced in [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §7, [`aes-arm/DEEP.md`](projects/robotics/aes-arm/DEEP.md).

---

## Section 10 — IoT (Adafruit IO / MQTT)

### 10.1 Setup-once lifecycle

- **Intent:** `wifi_set` and `iotplatform_login` are setup-only — they emit empty bodies into `main_repeat` and inject `mqttSetServer`, `mqttSetUsr`, `mqttSetTopic`, `mqttStart` into `setup()`.
- **Canonical example:** [`iot-coffee/DEEP.md`](projects/iot/iot-coffee/DEEP.md) §2 (full lifecycle walkthrough); [`tokysnake-iot/DEEP.md`](projects/games/tokysnake-iot/DEEP.md) §5 ("Setup-only blocks — `wifi_set` and `iotplatform_login` emit empty bodies; all their work is in synthesized `setups_` calls. The user can place them anywhere in the workspace and they still take effect at boot").
- **Pseudocode (canonical placement):**
  ```
  main_repeat:
    wifi_set("SSID", "PASS")       # body empty; effect is in setup()
    iotplatform_login("user", "key")
    # ... real work ...
  ```
- **Convention:** some authors put `wifi_set` + `iotplatform_login` at the top of `main_repeat`; others put them outside any loop. Both work.

### 10.2 Feed naming — `<user>/f/<feed>`; dotted convention for groups

- **Intent:** Adafruit IO feeds get a `<user>/f/<feed>` topic prefix automatically. Use dots in the feed name for group/channel structure (e.g. `gaggia.error`, `sensors.in1`).
- **Canonical examples:** [`iot-coffee/DEEP.md`](projects/iot/iot-coffee/DEEP.md) (`gaggia.error`, `gaggia.input`, `gaggia.temp`); [`tokyiot-demo/DEEP.md`](projects/iot/tokyiot-demo/DEEP.md) (`sensors.in1..in5`, `actuator.onoff`).

### 10.3 Publish-on-change (debounced)

- **Intent:** publish only when the value changes, not every tick.
- **Canonical example:** [`iot-coffee/DEEP.md`](projects/iot/iot-coffee/DEEP.md) §5 ("Publish-on-event: error code published only inside a `controls_if` branch").

### 10.4 Publish-on-timer

- **Intent:** sample every N seconds.
- **Canonical example:** [`iot-coffee/DEEP.md`](projects/iot/iot-coffee/DEEP.md) §5 ("Publish-on-timer: `timer_every` wrapping `iotplatform_publish`"); [`tokybot-weather-station/DEEP.md`](projects/iot/tokybot-weather-station/DEEP.md) §2.

### 10.5 Subscribe-and-actuate single feed

- **Intent:** one feed value → one immediate hardware action.
- **Canonical example:** [`tokyiot-demo/DEEP.md`](projects/iot/tokyiot-demo/DEEP.md) §5 ("Subscribe-as-actuator-bus — `actuator.onoff` drives `output`/`outservo` directly").

### 10.6 State-code mood lamp (one Number feed → if-ladder over animations)

- **Intent:** the cloud sends one integer; the device dispatches to N pre-built animations.
- **Canonical examples:**
  - [`iot-cortana/DEEP.md`](projects/iot/iot-cortana/DEEP.md) §5 ("Single-feed echo: publish back what you read. Matrix-as-animation-buffer: `matrix_set_all` to load a face, then iterate with `controls_repeat_ext` + `matrix_get` to drive serial RGB").
  - [`tokybot-weather-station/DEEP.md`](projects/iot/tokybot-weather-station/DEEP.md) §5 ("State-code mood lamp: one Number drives many animations via `controls_if` ladder + matrix").
- **Pseudocode:**
  ```
  mood = iotplatform_getdata("weather")
  if mood == 1: call sunny
  elif mood == 2: call cloudy
  elif mood == 3: call rainy
  ...
  ```

### 10.7 Three-feed appliance pattern (telemetry / alarm / command)

- **Intent:** the device publishes two feeds (one for state, one for alarms) and subscribes to one (command bus).
- **Canonical example:** [`iot-coffee/DEEP.md`](projects/iot/iot-coffee/DEEP.md) §2 (`gaggia.temp` for telemetry, `gaggia.error` for alarm, `gaggia.input` for command).

### 10.8 External-bridge data reducer (REST → bridge → MQTT)

- **Intent:** Tokymaker can't call arbitrary HTTP/JSON. Reduce the external API to one Number on one feed via a cloud function.
- **Canonical example:** [`iot-iss-tracker/DEEP.md`](projects/iot/iot-iss-tracker/DEEP.md) §5 ("External-bridge pattern: Tokymaker consumes a derived value, not raw API JSON. Single-number-protocol: one feed encodes the full state via small integers").

### 10.9 `iot_isconnected` reconnect gate

- **Intent:** don't publish or `getdata` if the MQTT link is down.
- **Canonical examples:**
  - Universally present in [`iot-cortana/DEEP.md`](projects/iot/iot-cortana/DEEP.md) §5 ("Connection-gated render: animations only run when `iot_isconnected` is true").
  - [`tokysnake-iot/DEEP.md`](projects/games/tokysnake-iot/DEEP.md) §5 ("Optional IoT via `iot_isconnected` guard — every `iotplatform_publish` and `iotplatform_getdata` lives inside an `if iot_isconnected` so the game runs offline").
  - [`tokymole/DEEP.md`](projects/games/tokymole/DEEP.md) §5.
  - [`iot-coffee/DEEP.md`](projects/iot/iot-coffee/DEEP.md) §5 ("Connection-gated UI: `iot_isconnected` flips OLED status and LED colour").
- **Footgun (!!):** missing the gate is a common bug. Some files in the corpus skip it (the `tokyiot-demo` starter publishes without the gate intentionally as a tutorial; production code should always gate). Cited in [`tokyiot-demo/DEEP.md`](projects/iot/tokyiot-demo/DEEP.md) §5 ("Publish-on-every-tick (no timer) — minimal cadence wrapper, acceptable for tutorials but exceeds Adafruit IO free-tier limits in production").

### 10.10 Local-fallback override via touchpads

- **Intent:** the device must still respond when offline; let a touchpad inject the same enum the cloud would.
- **Canonical example:** [`iot-cortana/DEEP.md`](projects/iot/iot-cortana/DEEP.md) §5 ("Cloud-or-touch input fan-in: an `or` between `istouchclicked` and `iotplatform_getdata` lets either source trigger a face"); [`tokybot-weather-station/DEEP.md`](projects/iot/tokybot-weather-station/DEEP.md) §5 ("Touchpad-as-override: same dispatcher accepts either `iotplatform_getdata` or `istouchclicked` as the input, so the device degrades gracefully when Wi-Fi is down").

### 10.11 Rate-limit caution for Adafruit free tier

- **Footgun (!!):** the free tier is roughly 30 messages/min. Publishing every `main_repeat` tick (every 50 ms = 1200/min) exceeds that immediately. Use `timer_every(2000)` or publish-on-change. Cited in [`tokyiot-demo/DEEP.md`](projects/iot/tokyiot-demo/DEEP.md) §5.

### 10.12 Subscribe-then-poll (cache pattern)

- **Intent:** `iotplatform_getdata("feed")` returns the most recent value cached by `mqttGetData` — safe to call every tick.
- **Canonical example:** [`tokysnake-iot/DEEP.md`](projects/games/tokysnake-iot/DEEP.md) §5 ("Subscribe-then-poll — `iotplatform_getdata('feed')` returns the most recent value cached by `mqttGetData`; safe to call every tick").

### 10.13 Sensor-threshold-trigger

- **Intent:** local sensor crosses a threshold → publish + actuate.
- **Canonical example:** [`iot-coffee/DEEP.md`](projects/iot/iot-coffee/DEEP.md) §5 ("Sensor-threshold-trigger: temperature compared via `logic_compare` → drives `output` PWM (heater) and a publish"); [`tokybot-weather-station/DEEP.md`](projects/iot/tokybot-weather-station/DEEP.md) §5.

---

## Section 11 — AR (browser runtime, not flashed)

The AR target runs in the browser. The JavaScript generator for AR blocks emits a scene-graph API; the Arduino generator is **absent** for these blocks — programs that mix AR and on-device code must be split into two files (one for the device, one for the browser).

### 11.1 Scene-graph-by-string-handle

- **Intent:** every AR object is named with a string; `ar_*_create(name, ...)` adds it, `ar_*_update(name, ...)` mutates it.
- **Canonical example:** [`ar-experiments/DEEP.md`](projects/ar/ar-experiments/DEEP.md) §6 ("String handles as object identity — the entire AR API is 'by name'. Misspelling a handle silently creates a second object").
- **Footgun:** typo in the handle = silent new object.

### 11.2 Create-once / update-each-frame

- **Intent:** in `setup()` (or above `async_loop`), call `ar_*_create` for every object; inside `async_loop`, only `ar_*_update` per frame.
- **Canonical example:** [`ar-experiments/DEEP.md`](projects/ar/ar-experiments/DEEP.md) §6.

### 11.3 AR + IoT dual stack

- **Intent:** the browser runs both AR and the MQTT subscriber; a separate on-device program publishes telemetry; the Adafruit IO account joins them.
- **Canonical example:** [`ar-iot/DEEP.md`](projects/ar/ar-iot/DEEP.md) §5–6 ("Browser-side networking: the only Tokymaker family where networking happens browser-side"; "Auth-then-poll: one-shot `login`, repeated `getdata` in `async_loop`; Remote → AR binding: a numeric IoT value becomes a text label, a model scale, or a colour"); also [`aes-arm/DEEP.md`](projects/robotics/aes-arm/DEEP.md) §5 ("AR companion file: rendering the same MQTT feeds in a browser AR scene via `ar_iotplatform_*` and `ar_*` primitives in an `async_loop`").

### 11.4 Debug axes overlay

- **Intent:** `ar_showhide_axes(true)` while authoring; remove for production.
- **Canonical example:** [`ar-experiments/DEEP.md`](projects/ar/ar-experiments/DEEP.md) §6.

### 11.5 Vector transforms

- **Intent:** `ar_position_3 / ar_rotation_3 / ar_scale_3` for full xyz; or scalar `*_set` for one axis.
- **Canonical example:** [`ar-experiments/DEEP.md`](projects/ar/ar-experiments/DEEP.md) §6.

### 11.6 Removal

- **Intent:** `ar_remove("name")` cleans up.
- **Canonical example:** [`ar-experiments/DEEP.md`](projects/ar/ar-experiments/DEEP.md) §6.

### 11.7 Threshold colouring (visual alarm)

- **Intent:** map a Number to red/green based on a threshold; common in AR-IoT dashboards.
- **Canonical example:** [`ar-iot/DEEP.md`](projects/ar/ar-iot/DEEP.md) §6.

---

## Section 12 — Procedure & module conventions (Ben's library style)

The corpus has a consistent convention pioneered by author "Ben" and used across `tokyjukebox`, `tokyclock`, `sound-frequencies-module`, `tokymodules-tutorials`.

### 12.1 `Function_Var1 / Function_Var2` → `Function_Out1` argument channels

- **Intent:** Blockly procedures (`procedures_defnoreturn`) cannot take arguments and be re-used. To still pass values, use global "channel" variables.
- **Canonical example:** [`sound-frequencies-module/DEEP.md`](projects/educational/sound-frequencies-module/DEEP.md) §5 ("Module convention: `Function_Var1/2/3` for inputs, `Function_Out1` for the result. Used by TokyJukebox (`Sound_GetFreq`, `Sound_InterpretValues`) and TokyClock (`Function_ReadFromMem_Var1`). Replicating this convention in MCP-generated modules keeps them compatible with Ben's library ecosystem").
- **Pattern:** before each call, set the input channels. The procedure reads from them and writes its result to `Function_Out1`.

### 12.2 Type-suffix naming (`_int`, `_bool`, `_float`)

- **Intent:** Blockly is untyped — encode the intended type in the variable name for human readers.
- **Canonical examples:** [`tokyclock/DEEP.md`](projects/clock-timer/tokyclock/DEEP.md) (`Clock_ActualVal`, `Clock_CountUpDown_bool`, `Time_Counter_int`, `Time_CounterMax_int`, `Time_CounterFactor_float`).

### 12.3 `console_print` blocks as inline comments

- **Intent:** Blockly has no comment block in the toolbox. Ben re-purposed `console_print` to hold documentation strings that survive XML round-trips.
- **Canonical example:** [`sound-frequencies-module/DEEP.md`](projects/educational/sound-frequencies-module/DEEP.md) §5 ("`console_print` blocks as inline `//` comments: Tokymaker has no comment block in Blockly, so Ben re-purposed `console_print` for documentation. Cost: each comment is one serial-print at runtime. Benefit: comments survive XML round-trips"); [`tokyjukebox/DEEP.md`](projects/audio/tokyjukebox/DEEP.md), [`tokyclock/DEEP.md`](projects/clock-timer/tokyclock/DEEP.md).
- **Footgun:** every comment is a serial print every time it runs. In hot loops, this floods the console — see [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §6 (49 prints per frame).

### 12.4 Game-loop scaffold (`def_Time_AtStart / def_ReadInput / def_Time_AtEnd / def_Time_ReduceTime`)

- **Intent:** a reusable "Tokygame" skeleton that handles frame timing, input debounce, and difficulty ramp.
- **Canonical example:** [`tokymodules-tutorials/DEEP.md`](projects/educational/tokymodules-tutorials/DEEP.md) §3b (`tokymodules_tokygame_base_4.2.xml`).
- **State vars:** `Time_Counter`, `Time_CounterMax_int`, `Time_CounterFactor_float`, `Game_Difficulty_int`, `Game_ActStep_int`, `Game_ActStep_bool`, `Time_Clicked_bool`, `LED_ResetBool`.
- **Frame structure:**
  ```
  main_repeat:
    clear_screen
    call def_Time_AtStart
    call def_ReadInput
    # (game-specific logic)
    call def_Time_AtEnd
    if level_advanced: call def_Time_ReduceTime
    update_screen
  ```

### 12.5 Comment-only procedures

- **Intent:** keep author notes inside the program by defining a `procedures_defnoreturn` that's never called.
- **Canonical example:** [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §5 ("Comment-only procedures (`doumentation`, `Improvements`) — Blockly Editor convention for keeping author notes inside the program rather than in the surrounding file"). Note: `doumentation` is misspelt — Blockly stores `mutation name="<exact>"`, so don't auto-correct names blindly.

---

## Section 13 — Anti-patterns & known bugs

### 13.1 `muteout` emits `outTone(pin, 0)` (Arduino-generator workaround, not a firmware bug)

- The firmware `outMute(pin)` itself is correct — it calls `ledcWrite(channel, 0)` (verified from firmware: actuator.cpp:167). The Blockly Arduino generator replaces the `outMute` call with `outTone(pin, 0)` instead (the original `outMute` line is commented out at `robot.js:249`). The tone-0 silences the speaker but is a workaround, not a clean stop — always pair `playnote/playtone` with `muteout` to bound the duration.
- Cited in [`tokybird/DEEP.md`](projects/games/tokybird/DEEP.md) §6, [`tug-of-war/DEEP.md`](projects/games/tug-of-war/DEEP.md), [`gamepad-ballgame/DEEP.md`](projects/games/gamepad-ballgame/DEEP.md) §7.

### 13.2 `array_setall` Arduino generator is commented out

- The block exists in the toolbox but its Arduino generator is disabled. Don't use `array_setall` — fall back to many `static_array_set` calls (see [`tokymaker-v2-demo/DEEP.md`](projects/educational/tokymaker-v2-demo/DEEP.md) §2 — 300 sets to load glyph tables).

### 13.3 `async_loop` JS-only

- See Section 1.6. Fails on Arduino target. AR / browser only.

### 13.4 `updateserialrgb` mode stickiness

- See Section 4.1. **Calling `updateserialrgb` once flips the strip to manual-flush permanently.** Subsequent `setserialrgb` no longer auto-flushes.

### 13.5 dotDrv ID 60..63 overlap (motor vs servo)

- `output(60, ...)` (motor PWM via `dotMotorWrite`) and `outservo(60, ...)` (servo via `dotServoSet`) target the same physical port via different APIs. Using both on `60..63` writes to the same hardware unpredictably. Pick one role per port.

### 13.6 Latched-but-never-reset booleans

- A common bug: a `GAMEPAD` boolean set TRUE on first slider read but never cleared, so the program is stuck in "gamepad mode" forever. Cited in `tokytank/DEEP.md` per the Phase 3 brief (the change-detector latch pattern §5 is the correct shape — keep the `prev_` update).

### 13.7 Leftover test code overriding earlier writes

- Some files end with a stray block like `outservo S1 = inRead(IN1)` that clobbers the carefully-built slider/button logic above. Cited in `ottoky-control-gamepad` family — always audit the last 10 blocks of a file before flashing.

### 13.8 Multiplexed pin 23 (OUT1) for NeoPixel + tone

- Several games (`tokymole`, `tokybird`, `tokyconnect4`) play `playnote` on OUT1 (pin 23) while also writing `setserialrgb(23, ...)`. Works because the events don't overlap, but it's fragile. Cited in [`tokybird/DEEP.md`](projects/games/tokybird/DEEP.md) §6, [`tokymole/DEEP.md`](projects/games/tokymole/DEEP.md) §6, [`tokyconnect/DEEP.md`](projects/games/tokyconnect/DEEP.md) §6.
- **Recommendation:** for new programs, split audio onto OUT4 (pin 5) or OUT5 (pin 27), keep OUT1 as a pure NeoPixel pin.

### 13.9 Multiple `main_repeat` stacks (sequential, not parallel)

- See Section 1.1. Top-level loop stacks concatenate into one synthesized loop. They run sequentially in the same 50 ms tick — not in parallel.

### 13.10 `disable_upload` locks programs into the board

- **Intent:** for classroom-deployed or loaned hardware, prevent accidental reflash.
- **Effect:** the board no longer accepts uploads at boot. Students must **hold button B at power-on** to allow reflashing.
- Cited in [`aes-arm/DEEP.md`](projects/robotics/aes-arm/DEEP.md) §5 ("`disable_upload` for classroom-deployed builds — locks the board so a held button B is required for re-flashing") and [`tokytank/DEEP.md`](projects/robotics/tokytank/DEEP.md) §5.

### 13.11 Counter-runaway in setup loops

- `asteroids` uses one counter variable across two setup loops without resetting between them; the indexer wraps via the firmware `(U8)(index-1)` cast. Works but fragile. Cited in [`asteroids/DEEP.md`](projects/games/asteroids/DEEP.md) §6.

### 13.12 Forgetting `update_screen`

- The OLED is double-buffered. Without a final `update_screen`, draws never reach the panel. Cited in [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §7 ("Removing `update_screen` from the render chain — frame buffer never flushes").

### 13.13 Console flood from `console_print` in hot loops

- Each `console_print` emits via `consolePrint(...)` (firmware 0xEE01 channel). 49+ prints per frame is feasible but can saturate the host serial console and drop frames on slow USB. Wrap behind a debug flag. Cited in [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §6, [`tokytetris/DEEP.md`](projects/games/tokytetris/DEEP.md) §6.

### 13.14 `delayms` inside the game loop

- Any `delayms` in the active game loop freezes input and animation. Reserve `delayms` for splash screens and audio sequencing only. Cited in [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §6, [`tokybird/DEEP.md`](projects/games/tokybird/DEEP.md) §7 ("Don't: replace `playnote` + `muteout` with `playnote` + `delayms` — the `delayms` will freeze the game").

### 13.15 Renaming Blockly procedures

- Procedure references are stored as `<mutation name="<exact>"/>`. Renaming the definition without updating every call site silently leaves the calls referencing a now-undefined name. Cited in [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §7.

### 13.16 Setting `read_input` SONAR via `math_mapinput` auto-injects `setHeadPort(0)`

- This locks out future Pixy use in the same program. Cited in [`brickbreaker/DEEP.md`](projects/games/brickbreaker/DEEP.md) §7.

### 13.17 More than 3 `webApp_receive` blocks (only the first 3 are reachable)

- The editor's mapping loop hard-stops at `i < 3` (`REMOTE_SLIDER_NUM = 3`,
  verified: validated-facts.md §"Limits"). A 4th, 5th, … `webApp_receive`
  block compiles fine but the editor will never resolve its variable name
  to a slot, and any `{type:'send', name}` from the webapp/agent will be
  dropped with a `console.warn('[WebApp] invalid slotId:', …)`. Silent
  data loss — the program "works" but the extra inputs do nothing.

### 13.18 LLM-driven program with no `webApp_receive` blocks (no live-control surface)

- A program with zero `webApp_receive` blocks has no slots for the
  AI-Agent or the MCP to drive. The LLM may still receive sensor data
  via `webApp_send`, but cannot actuate. Always include at least one
  `webApp_receive` per controllable parameter when authoring for the
  AI-Agent path (see §15).

### 13.20 Reordering `webApp_receive` blocks remaps slots silently

- Variable→slot mapping is by **document order** of `webApp_receive`
  blocks as scanned in the editor tab; there is no on-device manifest
  (per mcp-tool-spec-v2 §17 #17 and validated-facts.md §"Variable-to-slot
  mapping"). Drag-reordering the blocks in the editor — or any tool that
  rewrites the XML and reorders them — silently re-binds each variable
  to a new slot. The compiled patch keeps running with old slot indices
  while the webapp/agent now writes the wrong slot, so live-control
  appears to "swap channels" with no error. **Never reorder
  `webApp_receive` blocks once a program has been uploaded and a
  controlling client (webapp / agent / MCP) is paired against it.**

### 13.19 Relying on Profile A (`0x00FF/0xFF01`) for modern webapp/agent

- Profile A is the **legacy** text-JSON bridge (verified:
  validated-facts.md §"BLE service / characteristic IDs"). It is still
  wired in the editor (`02-ble-profile-a.js`) and silently no-ops if the
  device doesn't advertise `0x00FF`. The current webapp and the
  in-browser AI-Agent use **Profile B** (`0x00EE`/`0xEE01`) with binary
  funcId frames (0x81 outbound / 0x83 inbound). An MCP that targets
  Profile A will appear to connect and then send nothing the device
  acts on.

### 13.21 BLE upload framing — never wrap each chunk individually

- The `0xF1` patch upload uses **one** 5-byte header `[0xF1][len_hi][len_lo][~len_hi][~len_lo]`
  at the **start of the whole transmission**, then the rest of the patch
  bytes are streamed as **raw continuation bytes** across as many
  512-byte BLE writes as needed. The firmware parser
  (`main.cpp:236-308`, `Patch_t::update`) is byte-by-byte — it reads the
  header once, then accumulates payload bytes until `len` is exhausted.
- **Anti-pattern (Phase 6h regression):** re-emitting `[0xF1][len][~len]`
  in front of every BLE chunk. The firmware sees the second header as
  payload, the XOR checksum at the end of the file fails, and the patch
  is rejected with `Upload Failed!\n`. The browser editor's
  `makeBleFrame` (`public_v5/static/js/main.js:684, 751–810`) gets this
  right; the MCP's first cut got it wrong. Fixed in
  `src/tokymaker_mcp/ble/upload.py` — see `validated-facts.md` §"Phase
  6h BLE framing fix" and `firmware-api.md` §5.

---

## Section 14 — MCP authoring guidance

Use this section as the decision flow when a user asks for a new Tokymaker program. Each leaf points to a starting recipe.

### 14.1 "User wants a game"

1. **Start from the scaffold:** copy the [`tokymodules-tutorials/DEEP.md`](projects/educational/tokymodules-tutorials/DEEP.md) §3b game-loop scaffold (`def_Time_AtStart / def_ReadInput / def_Time_AtEnd / def_Time_ReduceTime`).
2. **Add state:** if you have ≥ 5 entities of the same kind (balls, bricks, pipes, asteroids), use Section 2.3 (object pool). Else inline scalar variables (Section 2.3 also cites the small-N alternative — `avoid-the-wall`).
3. **Pick a display strategy:**
   - **Side-scroller / dodger / shooter:** OLED + primitives (`screen_drawcircle`, `screen_drawline`) — model on [`tokybird`](projects/games/tokybird/DEEP.md), [`tokywars`](projects/games/tokywars/DEEP.md), [`brickbreaker`](projects/games/brickbreaker/DEEP.md).
   - **Board game:** OLED grid renderer with `screen_drawcircle` per cell — model on [`tokyconnect`](projects/games/tokyconnect/DEEP.md).
   - **Pixel-art arcade:** matrix sprite-table — model on [`gamepad-ballgame`](projects/games/gamepad-ballgame/DEEP.md) (§5 — `matrix_set_all` + `matrix_get`).
   - **LED-strip game:** model on [`tokyhero`](projects/games/tokyhero/DEEP.md) (1-D) or [`tokysnake`](projects/games/tokysnake/DEEP.md) (multi-strip grid).
4. **Add audio:** Section 5.2 (`playnote` + `muteout` for clicks) for SFX; Section 5.4 (parallel-array engine) for music.
5. **Add status LED:** Section 4.2 — pin 18 single LED, set in `main_repeat`.
6. **Game state:** boolean `gameover` + two-branch `if/else` (Section 1.9 boot pattern); splash via `repeat_until` (Section 1.7).
7. **Score IoT:** if needed, follow Section 10.1 + 10.9 — `wifi_set` + `iotplatform_login` + publish on game-over inside `iot_isconnected` (model: [`tokysnake-iot`](projects/games/tokysnake-iot/DEEP.md)).

### 14.2 "User wants IoT"

1. **Minimal publish:** start from [`tokyiot-demo`](projects/iot/tokyiot-demo/DEEP.md) (`iot-examples-to-start.xml`) — every IoT block at least once.
2. **Mood-lamp / animated dashboard:** model on [`iot-cortana`](projects/iot/iot-cortana/DEEP.md) (one Number feed → matrix face dispatcher).
3. **Multi-feed appliance:** model on [`iot-coffee`](projects/iot/iot-coffee/DEEP.md) (telemetry / alarm / command — Section 10.7).
4. **External-API consumption:** the device cannot speak HTTP — route through a cloud function. Model on [`iot-iss-tracker`](projects/iot/iot-iss-tracker/DEEP.md).
5. **Universal rules:**
   - Always wrap publish/getdata in `if iot_isconnected` (Section 10.9).
   - Always provide a touchpad override (Section 10.10).
   - Avoid publishing every tick — use `timer_every(2000)` or publish-on-change.

### 14.3 "User wants a robot"

1. **Identify the drive train:**
   - **Direct servo (Ottoky biped):** Section 8.1 — hand-coded gait. Model: [`ottoky-walker`](projects/robotics/ottoky-walker/DEEP.md).
   - **dotDrv motors (M1..M4 on OUT5):** Section 7.4 — `outputState` then `output`. Model: [`grua`](projects/robotics/grua/DEEP.md).
   - **dotDrv servos (S1..S8 on OUT5):** Model: [`ottoky-arm`](projects/robotics/ottoky-arm/DEEP.md), [`aes-arm`](projects/robotics/aes-arm/DEEP.md).
   - **Continuous-rotation servos as wheels:** Section 7.3. Model: [`tokybot-merchandising`](projects/robotics/tokybot-merchandising/DEEP.md), [`tokyroomba`](projects/robotics/tokyroomba/DEEP.md), [`tokytank`](projects/robotics/tokytank/DEEP.md).
2. **Pick a controller:**
   - **BLE gamepad:** Section 6.4 — `isGamepadButtonPressing` + `GamepadSliderInput`.
   - **Touchpads / buttons:** Section 6.1–6.2.
   - **MQTT remote:** model on [`telepresence-robot`](projects/robotics/telepresence-robot/DEEP.md).
3. **Movement pattern:**
   - **Teleop:** button-elseif (Section 8.2) or slider→servo (Section 8.3).
   - **Autonomous line follow:** Section 8.5–8.6 (Kp or full PID).
   - **Programmed sequences:** Section 8.9 (pre-recorded animation procedures).
4. **Smooth motion:** Section 7.5 (EMA filter + soft-start ramp).
5. **Multi-axis IK:** Section 8.13 (manual `atan` + sign reasoning, ×57.2958 to convert).

### 14.4 "User wants vision"

1. **Set head port** by calling `pixy_init(mode, addrLast=4)`. Mode 0 = colour blocks (CCC), mode 1 = line.
2. **Train signature 1** in PixyMon — corpus only uses sig-1.
3. **CCC mode workflow:**
   ```
   pixy_init(mode=0, addrLast=4)
   main_repeat:
     pixy_updateblocks
     if pixy_ishasblockkind(1):
       x = pixy_getblockattr(1, 10)
       width = pixy_getblockattr(1, 12)        # use as distance proxy
       drive_toward(x, width)
   ```
4. **Line mode workflow:**
   ```
   pixy_init(mode=1, addrLast=4)
   main_repeat:
     pixy_updateblocks
     midpoint = (pixy_getlineattr(0,10) + pixy_getlineattr(0,12)) / 2
     error = 0.5 - midpoint           # center setpoint
     drive(base - Kp*error, base + Kp*error)
   ```
5. **Barcode routing at intersections:** Section 9.5.
6. **Closed-loop tracking:** Section 8.5 (Kp) or Section 8.6 (full PID) — use `pid-exercise/DEEP.md` §2 as the canonical Blockly form.
7. **Never combine with sonar** (Section 9.9 head-port mutex).

### 14.5 "User wants display art"

- **8×8 matrix sprite animation:** Section 3.2 + Section 2.4 (palette LUT). Model: [`matrix-led-art`](projects/display/matrix-led-art/DEEP.md).
- **LED strip rainbow / gradient / sin:** Section 4.3–4.5. Model: [`led-strip-effects`](projects/display/led-strip-effects/DEEP.md), [`hypercube`](projects/display/hypercube/DEEP.md).
- **OLED scrolling waveform:** Section 3.5. Model: [`plotter`](projects/art/plotter/DEEP.md).
- **Splash / boot animation:** Section 3.7 + Section 1.7 (`repeat_until` gate). Model: [`splash`](projects/art/splash/DEEP.md).
- **Multi-modal coordinated greeting card:** Section 5.4 + Section 4.1 + Section 3.7. Model: [`tokyxmas-greeting`](projects/art/tokyxmas-greeting/DEEP.md).
- **Iterative recursive fractal:** Section 2.9. Model: [`fractal`](projects/art/fractal/DEEP.md).

### 14.6 "User wants educational / module"

- **Pure module (callable from other programs):** Section 12.1 — `Function_Var1/2` → `Function_Out1` channels. Model: [`sound-frequencies-module`](projects/educational/sound-frequencies-module/DEEP.md), [`tokymodules-tutorials`](projects/educational/tokymodules-tutorials/DEEP.md) §3a.
- **PID demo:** Section 8.6 + [`pid-exercise/DEEP.md`](projects/educational/pid-exercise/DEEP.md) §2.
- **Custom-font / logo demo:** Section 2.10 + [`tokymaker-v2-demo/DEEP.md`](projects/educational/tokymaker-v2-demo/DEEP.md).

### 14.7 "User wants AR"

- **Browser target only.** Sections 11.1–11.6. Model: [`ar-experiments`](projects/ar/ar-experiments/DEEP.md).
- **AR-IoT dashboard:** Section 11.3. Model: [`ar-iot`](projects/ar/ar-iot/DEEP.md), [`aes-arm`](projects/robotics/aes-arm/DEEP.md) AR companion file.

### 14.8 Universal sanity checklist (apply before shipping any new program)

1. [ ] At most 12 `timer_every` blocks total. IDs 0/1 reserved if any Ottoky helper is present.
2. [ ] Every `playnote` / `playtone` is followed by a `muteout` (with optional `delayms` between).
3. [ ] Every `iotplatform_publish` / `iotplatform_getdata` is gated by `if iot_isconnected` — unless this is a literal tutorial.
4. [ ] If any `updateserialrgb` is present, every `setserialrgb` is followed by an `updateserialrgb` later in the same frame.
5. [ ] OLED renders end with exactly one `update_screen` per frame.
6. [ ] No `delayms` inside the active game loop (splash/audio only).
7. [ ] If `pixy_*` blocks are present, no `ultrasonic_read` / SONAR `math_mapinput` (head-port mutex).
8. [ ] If `dotdrv_*` is present, no naked `output` on OUT5 — use dotMotor/dotServo APIs.
9. [ ] Servo angles clamped to 0..180 (or 70..110 trim for Ottoky) before `outservo`.
10. [ ] `disable_upload` is **not** present unless the user explicitly asked for a classroom-locked build.

---

## Section 15 — LLM-controllable program contract

A Tokymaker program is **LLM-controllable** when it explicitly declares the
sensor/actuator surface that a live LLM client (the in-browser AI-Agent
today, the MCP tomorrow) can read and write at runtime. The contract is
declared **in Blockly** via two block types:

- **Intent:** expose at least one `webApp_send` block per observable
  sensor the LLM should see, and at least one `webApp_receive` block per
  controllable parameter the LLM should drive. The set of `webApp_send`
  names becomes the LLM's perception vector; the set of `webApp_receive`
  names becomes its action vector.
- **Hard cap:** **at most 3 `webApp_receive` blocks per program**
  (`REMOTE_SLIDER_NUM = 3` in firmware; verified: validated-facts.md
  §"Limits"). Slots are shared with the BLE gamepad sliders — a program
  that uses both gamepad and AI-Agent control simultaneously will fight
  for the same 3 registers.
- **Block order is the contract.** The editor maps variable name → slot
  index by scanning `webApp_receive` blocks in **workspace document order**
  (`_getBlocksByType('webApp_receive')`; verified: validated-facts.md
  §"Variable-to-slot mapping"). Reordering reorders the slots; no
  on-device manifest exists to recover from a mismatch.
- **Value-range canonical phrasing** (mirror in `hardware-map.md` §15.5,
  `block-dictionary.md` webapp entries, `MCP-OVERVIEW.md` §5):
  - Wire-level: strictly **0..255 integer** per slot.
  - Auto-built webapp UI: **0..100** sliders by default; UI scales
    whatever range the prompt specifies.
  - Browser → device clamp: any browser-side value is clamped to
    **0..255 byte** before BLE write.
  - Authoring tip: prompt the LLM with the wire range, not the UI range.
  - (verified: validated-facts.md §"BLE frames"; clamp at
    `01-ble-slider-fallback.js:34`.)
- **Canonical example:** (after Wave 3) the rotation-game family or
  `mini-iot-projects-to-start` — both declare a small sensor + actuator
  surface in 1–3 `webApp_send` and 1–3 `webApp_receive` blocks around a
  `main_repeat` loop. See also §6.5 for the WebApp typed bridge and
  `agent-architecture.md` §10 for the precedent the MCP follows.
- **Scaffold (illustrative XML):**

```xml
<block type="main_repeat">
  <statement name="DO">
    <block type="webApp_send">
      <field name="VAR">distance</field>
      <value name="VALUE"><block type="ultrasonic_read"/></value>
      <next>
        <block type="webApp_receive">
          <field name="VAR">motor_speed</field>
        </block>
      </next>
    </block>
  </statement>
</block>
```

- **Footgun (!!):** reordering `webApp_receive` blocks in the workspace
  silently reorders which slot each variable lands in. An LLM that
  rewrites the program preserving names but changing block order will
  break the slot mapping with no compile-time warning.

---

## Section 16 — Two-mode control loop (reflash vs slider)

The MCP has two distinct ways to change a robot's behavior; the LLM must
pick the right one for the request.

- **Reflash mode** — change the *program*. New Blockly XML → compile →
  patch.bin → BLE upload. Wall-clock: ~5–15 s. Use when the user wants
  new behavior, a new sensor, a different state machine, or any change
  that adds/removes blocks.
- **Slider mode** — change a *parameter* in a running program. Send a
  funcId `0x81` frame `[slotId, value]` on `0xEE01`. Wall-clock: <50 ms
  round-trip. Use when the user wants to tune speed/gain/threshold of a
  parameter the program *already* exposes via a `webApp_receive` block.
  (verified: validated-facts.md §"BLE frames")

Decision rule: if the parameter the LLM wants to change is already wired
to a `webApp_receive` variable, **prefer slider mode** — it preserves the
running state and is 100× faster. If the change requires touching block
structure (new sensor, new conditional, new actuator), reflash. The
classroom workflow benefits most from this split: students iterate on
behavior in slider mode and only reflash when the *shape* of the program
changes.

---

## Appendix A — Pattern → Family cross-reference

| Pattern | Canonical family DEEP |
|---|---|
| `main_repeat` frame clock | [tokysnake](projects/games/tokysnake/DEEP.md) |
| `timer_every` multi-rate | [tokypong](projects/games/tokypong/DEEP.md), [tokysnake](projects/games/tokysnake/DEEP.md), [warpdrive](projects/games/warpdrive/DEEP.md) |
| Counter-tick (zero-timer) | [tokyjukebox](projects/audio/tokyjukebox/DEEP.md), [tokyclock](projects/clock-timer/tokyclock/DEEP.md) |
| Edge vs level input | [grua](projects/robotics/grua/DEEP.md), [tokyclock](projects/clock-timer/tokyclock/DEEP.md), [ottoky-control-gamepad](projects/controllers/ottoky-control-gamepad/DEEP.md) |
| `repeat_counter % N` divider | [tokytetris](projects/games/tokytetris/DEEP.md) |
| `async_loop` (AR) | [ar-experiments](projects/ar/ar-experiments/DEEP.md), [ar-iot](projects/ar/ar-iot/DEEP.md) |
| `repeat_until` splash | [brickbreaker](projects/games/brickbreaker/DEEP.md), [gamepad-ballgame](projects/games/gamepad-ballgame/DEEP.md) |
| Bounded loop as `while` | [fractal](projects/art/fractal/DEEP.md) |
| State-machine boot | [tokyroomba](projects/robotics/tokyroomba/DEEP.md), [brickbreaker](projects/games/brickbreaker/DEEP.md) |
| Ring buffer (snake) | [tokysnake](projects/games/tokysnake/DEEP.md) |
| 2-D grid | [tokytetris](projects/games/tokytetris/DEEP.md), [tokyconnect](projects/games/tokyconnect/DEEP.md), [brickbreaker](projects/games/brickbreaker/DEEP.md) |
| Object pool | [tokybird](projects/games/tokybird/DEEP.md), [tokywars](projects/games/tokywars/DEEP.md), [asteroids](projects/games/asteroids/DEEP.md), [gamepad-ballgame](projects/games/gamepad-ballgame/DEEP.md), [brickbreaker](projects/games/brickbreaker/DEEP.md) |
| Palette LUT | [led-strip-effects](projects/display/led-strip-effects/DEEP.md), [tokyhero](projects/games/tokyhero/DEEP.md) |
| Trajectory recording | [tokypet](projects/robotics/tokypet/DEEP.md), [aes-arm](projects/robotics/aes-arm/DEEP.md), [ottoky-arm](projects/robotics/ottoky-arm/DEEP.md) |
| Pre-baked IK interp | [tokypet](projects/robotics/tokypet/DEEP.md) (§3c) |
| Note-event tables | [tokyjukebox](projects/audio/tokyjukebox/DEEP.md) |
| Array-by-runtime-index dispatcher | [tokymodules-tutorials](projects/educational/tokymodules-tutorials/DEEP.md) (§3a) |
| Iterative recursion | [fractal](projects/art/fractal/DEEP.md) |
| Glyph table | [tokymaker-v2-demo](projects/educational/tokymaker-v2-demo/DEEP.md) |
| OLED clear/draw/flush | [ottoky-eyes](projects/display/ottoky-eyes/DEEP.md), [splash](projects/art/splash/DEEP.md), [brickbreaker](projects/games/brickbreaker/DEEP.md) |
| 8x8 matrix sprite table | [matrix-led-art](projects/display/matrix-led-art/DEEP.md) |
| `matrix_set_all` bulk | [matrix-led-art](projects/display/matrix-led-art/DEEP.md), [iot-cortana](projects/iot/iot-cortana/DEEP.md), [gamepad-ballgame](projects/games/gamepad-ballgame/DEEP.md) |
| Composite eye | [ottoky-eyes](projects/display/ottoky-eyes/DEEP.md) |
| Scrolling waveform | [plotter](projects/art/plotter/DEEP.md) |
| Two-point gauge line | [tug-of-war](projects/games/tug-of-war/DEEP.md) |
| Procedure-per-letter | [tokymaker-v2-demo](projects/educational/tokymaker-v2-demo/DEEP.md), [splash](projects/art/splash/DEEP.md) |
| NeoPixel auto-flush footgun | [hypercube](projects/display/hypercube/DEEP.md), [gamepad-ballgame](projects/games/gamepad-ballgame/DEEP.md) |
| NeoPixel-as-status (pin 18) | [avoid-the-wall](projects/games/avoid-the-wall/DEEP.md), [tug-of-war](projects/games/tug-of-war/DEEP.md), [tokymole](projects/games/tokymole/DEEP.md) |
| HSV rainbow | [led-strip-effects](projects/display/led-strip-effects/DEEP.md) |
| Lerp gradient | [led-strip-effects](projects/display/led-strip-effects/DEEP.md) |
| Phase-shifted sin | [hypercube](projects/display/hypercube/DEEP.md) |
| Clap debounce | [led-strip-effects](projects/display/led-strip-effects/DEEP.md) |
| Bar-graph EQ | [led-strip-effects](projects/display/led-strip-effects/DEEP.md) |
| NeoPixel grid | [tokysnake](projects/games/tokysnake/DEEP.md) |
| `playnote` + `delayms` blocking | [tokyjukebox](projects/audio/tokyjukebox/DEEP.md), [tokyxmas-greeting](projects/art/tokyxmas-greeting/DEEP.md) |
| `playnote` + `muteout` chirp | [tokybird](projects/games/tokybird/DEEP.md) |
| `playtone` + `delayms` + `muteout` | [tug-of-war](projects/games/tug-of-war/DEEP.md), [gamepad-ballgame](projects/games/gamepad-ballgame/DEEP.md) |
| Note-list parallel-array engine | [tokyjukebox](projects/audio/tokyjukebox/DEEP.md) |
| Pitch→Hz LUT | [sound-frequencies-module](projects/educational/sound-frequencies-module/DEEP.md) |
| Audio as master clock | [tokyxmas-greeting](projects/art/tokyxmas-greeting/DEEP.md) |
| Tune as procedure | [tokymole](projects/games/tokymole/DEEP.md) |
| Buttons A/B | [brickbreaker](projects/games/brickbreaker/DEEP.md), [gamepad-ballgame](projects/games/gamepad-ballgame/DEEP.md) |
| Touchpads | [tokysnake](projects/games/tokysnake/DEEP.md) |
| Analog IN1..5 | [tokytetris](projects/games/tokytetris/DEEP.md), [brickbreaker](projects/games/brickbreaker/DEEP.md) |
| BLE gamepad | [tokybot-merchandising](projects/robotics/tokybot-merchandising/DEEP.md), [ottoky-control-gamepad](projects/controllers/ottoky-control-gamepad/DEEP.md) |
| WebApp bridge | [tokybot-merchandising](projects/robotics/tokybot-merchandising/DEEP.md) |
| Ultrasonic | [tokyroomba](projects/robotics/tokyroomba/DEEP.md), [aes-arm](projects/robotics/aes-arm/DEEP.md) |
| Analog-as-selector | [tokyconnect](projects/games/tokyconnect/DEEP.md) |
| `output` PWM idle threshold | [grua](projects/robotics/grua/DEEP.md) |
| `outservo` standard | [aes-arm](projects/robotics/aes-arm/DEEP.md), [ottoky-arm](projects/robotics/ottoky-arm/DEEP.md) |
| Cont-rotation servo wheel | [tokybot-merchandising](projects/robotics/tokybot-merchandising/DEEP.md), [tokyroomba](projects/robotics/tokyroomba/DEEP.md), [tokytank](projects/robotics/tokytank/DEEP.md) |
| Direction-then-speed | [grua](projects/robotics/grua/DEEP.md) |
| EMA + soft-start | [ottoky-face-servo](projects/robotics/ottoky-face-servo/DEEP.md) |
| Clamp before write | [pid-exercise](projects/educational/pid-exercise/DEEP.md) |
| Change-detector latch | [tokytank](projects/robotics/tokytank/DEEP.md) |
| Direct-servo gait | [ottoky-walker](projects/robotics/ottoky-walker/DEEP.md) |
| Diff-drive button elseif | [tokytank](projects/robotics/tokytank/DEEP.md) |
| Slider→servo proportional | [grua](projects/robotics/grua/DEEP.md) |
| Diff-drive math | [tokybot-merchandising](projects/robotics/tokybot-merchandising/DEEP.md) |
| Kp line follower | [linefollower](projects/vision/linefollower/DEEP.md) |
| Full PID | [pid-exercise](projects/educational/pid-exercise/DEEP.md), [chasing-ball](projects/vision/chasing-ball/DEEP.md), [tokypixy-tankhunter](projects/vision/tokypixy-tankhunter/DEEP.md) |
| Detection-gated update | [chasing-ball](projects/vision/chasing-ball/DEEP.md) |
| Boot splash + breathing | [tokyroomba](projects/robotics/tokyroomba/DEEP.md) |
| Pre-recorded animations | [tokybot-merchandising](projects/robotics/tokybot-merchandising/DEEP.md) |
| MQTT-as-duration | [telepresence-robot](projects/robotics/telepresence-robot/DEEP.md) |
| Asymmetric drift comp | [telepresence-robot](projects/robotics/telepresence-robot/DEEP.md) |
| Phase-offset legs | [tokypet](projects/robotics/tokypet/DEEP.md) |
| IK with stock math | [ottoky-arm](projects/robotics/ottoky-arm/DEEP.md), [tokypet](projects/robotics/tokypet/DEEP.md) |
| Pot-tunable params | [tokypet](projects/robotics/tokypet/DEEP.md) |
| Pixy init/update/read | [camera-cccc](projects/vision/camera-cccc/DEEP.md), [camera-line-leo](projects/vision/camera-line-leo/DEEP.md) |
| Octal-packed sig filter | [camera-cccc](projects/vision/camera-cccc/DEEP.md) |
| Barcode routing | [linefollower](projects/vision/linefollower/DEEP.md), [self-driving-porche](projects/vision/self-driving-porche/DEEP.md) |
| OLED debug line vector | [camera-line-leo](projects/vision/camera-line-leo/DEEP.md), [self-driving-porche](projects/vision/self-driving-porche/DEEP.md) |
| Vision mode machine | [tokypixy-tankhunter](projects/vision/tokypixy-tankhunter/DEEP.md) |
| WiFi/login setup-only | [iot-coffee](projects/iot/iot-coffee/DEEP.md), [tokysnake-iot](projects/games/tokysnake-iot/DEEP.md) |
| Feed naming dotted | [iot-coffee](projects/iot/iot-coffee/DEEP.md), [tokyiot-demo](projects/iot/tokyiot-demo/DEEP.md) |
| Publish on change | [iot-coffee](projects/iot/iot-coffee/DEEP.md) |
| Publish on timer | [iot-coffee](projects/iot/iot-coffee/DEEP.md), [tokybot-weather-station](projects/iot/tokybot-weather-station/DEEP.md) |
| Subscribe-and-actuate | [tokyiot-demo](projects/iot/tokyiot-demo/DEEP.md) |
| Mood-lamp dispatcher | [iot-cortana](projects/iot/iot-cortana/DEEP.md), [tokybot-weather-station](projects/iot/tokybot-weather-station/DEEP.md) |
| 3-feed appliance | [iot-coffee](projects/iot/iot-coffee/DEEP.md) |
| External-bridge | [iot-iss-tracker](projects/iot/iot-iss-tracker/DEEP.md) |
| `iot_isconnected` gate | [iot-cortana](projects/iot/iot-cortana/DEEP.md), [tokysnake-iot](projects/games/tokysnake-iot/DEEP.md), [tokymole](projects/games/tokymole/DEEP.md) |
| Local-fallback override | [iot-cortana](projects/iot/iot-cortana/DEEP.md), [tokybot-weather-station](projects/iot/tokybot-weather-station/DEEP.md) |
| Subscribe-then-poll | [tokysnake-iot](projects/games/tokysnake-iot/DEEP.md) |
| Sensor-threshold publish | [iot-coffee](projects/iot/iot-coffee/DEEP.md) |
| AR scene-by-handle | [ar-experiments](projects/ar/ar-experiments/DEEP.md) |
| AR create/update split | [ar-experiments](projects/ar/ar-experiments/DEEP.md) |
| AR+IoT dual stack | [ar-iot](projects/ar/ar-iot/DEEP.md), [aes-arm](projects/robotics/aes-arm/DEEP.md) |
| AR threshold colour | [ar-iot](projects/ar/ar-iot/DEEP.md) |
| `Function_Var1/Out1` channels | [sound-frequencies-module](projects/educational/sound-frequencies-module/DEEP.md), [tokyjukebox](projects/audio/tokyjukebox/DEEP.md), [tokymodules-tutorials](projects/educational/tokymodules-tutorials/DEEP.md) |
| Type-suffix naming | [tokyclock](projects/clock-timer/tokyclock/DEEP.md) |
| `console_print` as comment | [sound-frequencies-module](projects/educational/sound-frequencies-module/DEEP.md), [tokyclock](projects/clock-timer/tokyclock/DEEP.md), [tokyjukebox](projects/audio/tokyjukebox/DEEP.md) |
| Game-loop scaffold | [tokymodules-tutorials](projects/educational/tokymodules-tutorials/DEEP.md) (§3b) |
| Comment-only procedures | [brickbreaker](projects/games/brickbreaker/DEEP.md) |

---

## Appendix B — Block-ID quick index (cookbook subset)

Pulled from `block-dictionary.md` and `blocks.json`. Only the IDs most frequently invoked in this cookbook are listed; consult the dictionary for the full set.

**Control flow:** `main_repeat`, `repeat_counter`, `timer_every`, `async_loop`, `delayms`, `controls_if`, `controls_repeat_ext`, `repeat_until`, `logic_compare`, `logic_operation`, `logic_negate`, `logic_boolean`.

**State / math:** `variables_set`, `variables_get`, `math_change`, `math_arithmetic`, `math_number`, `math_modulo`, `math_map`, `math_mapinput`, `math_single` (SIN/COS/SQRT/ABS), `math_random_int` (`random`).

**Arrays / matrix:** `static_array_set`, `static_array_get`, `matrix_set_one`, `matrix_set_all`, `matrix_get`.

**OLED:** `clear_screen`, `screen_setcursor`, `screen_settextsize`, `print_screen`, `screen_drawline`, `screen_drawcircle`, `screen_fillcircle`, `screen_drawPixel`, `update_screen`, `screen_println`.

**NeoPixel:** `setserialrgb`, `clrserialrgb`, `updateserialrgb`.

**Audio:** `playnote`, `playtone`, `muteout`.

**Input:** `isbuttonclicked`, `isbuttonpressing`, `istouchclicked`, `istouchpressing`, `read_input`, `ultrasonic_read`, `isGamepadButtonClicked`, `isGamepadButtonPressing`, `GamepadSliderInput`, `webApp_send`, `webApp_receive`.

**Actuators:** `output`, `outputState`, `outservo`, `dotdrv_init`.

**Vision:** `pixy_init`, `pixy_updateblocks`, `pixy_ishasblockkind`, `pixy_getblockattr`, `pixy_getlineattr` (line mode), `pixy_setnextturn`, `pixy_getlinebarcode`.

**IoT:** `wifi_set`, `iotplatform_login`, `iotplatform_publish`, `iotplatform_getdata`, `iot_isconnected`.

**AR:** `ar_*_create`, `ar_*_update`, `ar_position_3`, `ar_rotation_3`, `ar_scale_3`, `ar_remove`, `ar_showhide_axes`, `ar_iotplatform_*`.

**Procedures / text / debug:** `procedures_defnoreturn`, `procedures_callnoreturn`, `text_join_str_num`, `console_print`.

---

*End of patterns.md. For deeper context on any pattern, follow the family DEEP link. For block-level reference, consult `block-dictionary.md`. For ground-truth block IDs, consult `blocks.json`.*
