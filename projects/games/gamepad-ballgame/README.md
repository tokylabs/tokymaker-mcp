# Gamepad Ballgame

**Topic:** games · **Secondary:** controllers-gamepad · **Complexity:** complex · **Author(s):** gamepad, root · **Files:** 4

## Objective
A "dodge / shoot the falling balls" arcade game with four progressively more polished variants. A ship at row 60 is moved horizontally by an input scheme that varies per file (touchpads, onboard buttons, or BLE gamepad). Three (or more) `ball*` obstacles fall from the top; when a ball reaches the player row the score updates, and collisions end the game. `gamepad-array-5.xml` is the most advanced version: it adds shooting, a ball pool stored in firmware static arrays, an icon row rendered from the global 8x8 matrix, NeoPixel meter, motor-output buzzer (`output`/`playtone`), and a `Game over screen` procedure.

## Hardware required
- Touchpads TP1..TP3 — `istouchclicked` (`game.xml`, `gamepad_ballgame.xml`)
- Buttons A=0, B=1 — `isbuttonclicked` (`game-buttons.xml`, `gamepad-array-5.xml`)
- Analog input IN1 — `read_input` / `math_map` (paddle-style control)
- On-head NeoPixel pin 18 — `setserialrgb`, `clrserialrgb`
- Buzzer via `playtone` / `muteout` / `output` (PWM)
- OLED 128x64 — every common `screen_*` block
- Global static arrays (advanced variant) — ball pool
- Global 8x8 matrix (advanced variant) — sprite for the icon row

## Key blocks used
- `isbuttonclicked` / `istouchclicked` / `read_input` — three different input layers across the variants
- `math_change` on `ball*` Y — fall physics
- `random` — re-seed ball X on respawn
- `static_array_set` / `static_array_get` + `repeat_counter` — ball pool (advanced)
- `procedures_defnoreturn` (7 procs in `gamepad-array-5.xml`): `player`, `initial ball generation`, `check collision`, `check shoot`, `check generate new ball`, `Game over screen`, `check shoot collision`
- `matrix_set_all` / `matrix_get` — 8x8 icon sprite painted into a row of the HUD
- `setserialrgb` / `clrserialrgb` (pin 18) — alive/dead status LED
- `playtone` / `muteout` / `output` — short SFX
- `screen_drawcircle` / `screen_fillcircle` / `screen_drawPixel` — sprites
- `text_join_str_num` — score HUD

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/game.xml` | 226 | Earliest variant — touch inputs, three balls, no procs, no audio yet |
| `xml/game-buttons.xml` | 234 | Same engine but inputs rewired to onboard buttons; small tuning differences |
| `xml/gamepad_ballgame.xml` | 356 | Adds NeoPixel meter, `playtone`/`muteout` SFX, `delayms` SFX gating, ten `setserialrgb` calls for an animation |
| `xml/gamepad-array-5.xml` | 371 | Largest: procedure-factored, ball pool in firmware arrays, shooting, icon row from the 8x8 matrix, Game-Over procedure |

## MCP relevance
- Shows a **single game design re-implemented four ways**, which is gold for an LLM learning what is "engine" vs "input" vs "polish":
  - `game.xml` → minimum viable loop
  - `game-buttons.xml` → input swap
  - `gamepad_ballgame.xml` → polish layer (SFX + LED)
  - `gamepad-array-5.xml` → refactor into procedures + array pool + new feature (shooting)
- The advanced variant illustrates **ball-pool-in-an-array**: keep ball positions in `array[*]` indexed by `repeat_counter`, so the number of balls is a parameter, not a wall of `ball1/ball2/ball3` vars.
- Cross-cutting demo of the **NeoPixel-as-status-LED** convention (pin 18, index 1) — every Tokymaker game in this family uses it the same way.
- Confirms `output` (PWM 0..100) is used for a buzzer in `gamepad_ballgame.xml` (not just LED dimming).

## Snippet
Per-frame core (shared across variants):

```
main_repeat:
  clear_screen
  # input (one of):
  #   if isTouchClicked(TP1): ship -= step       (game.xml, gamepad_ballgame.xml)
  #   if isButtonClicked(A):  ship -= step       (game-buttons.xml, gamepad-array-5.xml)
  ship = clamp(ship, 0, 120)

  # three falling balls (or a pool in gamepad-array-5):
  ball1_y += speed;  if ball1_y > 64: ball1_y = 0; ball1_x = random(0..120); score += 1
  ball2_y += speed;  if ball2_y > 64: ball2_y = 0; ball2_x = random(0..120); score += 1
  ball3_y += speed;  if ball3_y > 64: ball3_y = 0; ball3_x = random(0..120); score += 1

  # collide
  for each ball b:
    if |b_x - ship| < r and b_y > 56: gameover = TRUE; playtone(...); delay; muteout
  serialRgbSet(18, 1, red, 0, 0)                  # alive

  screen_setcursor(ship, 60); screen_fillcircle(r=3)   # ship
  ...draw each ball at (b_x, b_y)...
  print "Score "+score
  update_screen
```

See `DEEP.md` for a per-file architecture table and the advanced variant's procedure call graph.
