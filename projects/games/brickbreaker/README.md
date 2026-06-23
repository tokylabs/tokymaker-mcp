# Brick Breaker

**Topic:** games · **Secondary:** display-matrix-led, arrays · **Complexity:** complex · **Author(s):** tracy · **Files:** 1

## Objective
Full Arkanoid clone on the OLED. A paddle moved by analog input bounces a ball at increasing speed; a randomised brick layout (re-built per level) must be cleared. Hits explode the brick (animated counter) and award score. Lives are drawn as small icons; clearing all bricks shows a win banner and advances `level`. The author factored the program into 24 procedures (`init*`, `*_draw`, `bounce*`, `splash*`, `checkButtons`, `loseOneLife`, `win_draw`, `lose_draw`) — a strong reference for procedure-driven game architecture in Tokymaker.

## Hardware required
- IN1/analog input — `read_input` for paddle X
- Buttons A=0, B=1 — `isbuttonclicked` (pause / start, via `checkButtons`)
- OLED 128x64 — every `screen_*` primitive: `screen_drawline`, `screen_drawPixel`, `screen_drawcircle`, `screen_fillcircle`, `screen_setcursor`, `screen_settextsize`, `screen_println`, `print_screen`, `clear_screen`, `update_screen`
- Global static arrays — `static_array_set` / `static_array_get` store the brick grid

## Key blocks used
- `procedures_defnoreturn` x24 / `procedures_callnoreturn` — modular architecture
- `controls_repeat_ext` + `repeat_counter` — iterate over brick rows / brick array
- `static_array_set` / `static_array_get` — brick lifetimes / column data
- `random` — randomised brick generation (`init_brickRandom*`)
- `repeat_until` — splash/wait gates
- `controls_if` + chained `logic_compare` — collision tests (`bounceEdge`, `bouncePaddle`, `bounceBrick`)
- `math_change` on `ball_x` / `ball_y` — physics integrator
- `console_print` (49x) — heavy use of console for debugging (the author left tracing in)
- `delayms` — frame pacing on top of `main_repeat`'s 50 ms tick

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/brickbreaker_v2.1.xml` | 1127 | v2 by tracy; the largest game in the corpus and the most procedurally factored |

## MCP relevance
- Best-in-class reference for **procedure-driven game architecture** in Tokymaker Blockly — splits `init` / `draw` / `physics` / `input` / `state` into named procs, all called from a thin `main_repeat`.
- Demonstrates **arrays as a 2-D brick grid**: row/column indexing via arithmetic on a flat array, with `brick_count` and `max_bricks` driving the win condition.
- Shows the **"explosion as a counter"** trick: an `explode_x`/`explode_y`/`explode_counter` triple animates a hit without an FSM — the counter decays each frame and `explode_draw` renders bigger/smaller circles based on its value.
- Heavy `console_print` usage shows the **debug HUD pattern** — `consolePrint(String("name=") + String(val))` is the standard Tokymaker logging idiom (cf. `text_join_str_num`).
- Confirms `repeat_counter` works both inside `main_repeat` and inside `controls_repeat_ext`; the author uses 70+ instances.

## Snippet
```
# top-level (greatly abridged)
call init                # build random brick layout via init_brickRandom*
call splashLogo
call splashControls

main_repeat:
  call checkButtons        # paddle from analog input; pause toggle from button A
  if not isPause:
    call ball_draw         # screen_drawcircle at (ball_x, ball_y)
    call paddle_draw       # screen_drawline at row 60, x = paddle_x..paddle_x+paddle_width
    call brick_draw        # walks the array; static_array_get > 0 → draw rectangle
    call explode_draw      # countdown circles
    call life_draw         # life icons in top corner
    call bounceEdge        # flip ball_move_x/y at screen edges
    call bouncePaddle      # if intersect paddle: flip ball_move_y, tweak ball_move_x
    call bounceBrick       # walk array, on hit: static_array_set 0, brick_count--, spawn explode
    ball_x += ball_move_x
    ball_y += ball_move_y
    if brick_count <= 0: call win_draw; level++; call init
  update_screen
```

See `DEEP.md` for the architecture diagram, per-procedure walkthrough, and authoring guidance.
