# TokyWars

**Topic:** games · **Secondary:** display-matrix-led · **Complexity:** complex · **Author(s):** Community codes (originally Ben) · **Files:** 1

## Objective
Space-wars / arcade shooter on the Tokymaker by Ben. Ship and enemies are drawn on the OLED (using `screen_drawline`, `screen_setcursor`); the side NeoPixel strips show power-up / damage state; analog inputs IN3=32 and IN5=35 (plus IN1, IN2, IN4) drive the ship. Heavy use of `math_arithmetic` and `math_single` for vector physics (sin/cos for projectile angles).

## Hardware required
- OLED via `screen_drawline` (14 calls — ship outline, lasers, enemy bodies), `screen_setcursor`, `screen_settextsize`, `screen_println`, `print_screen`, `clear_screen`, `update_screen`
- NeoPixel via `setserialrgb` (30) / `clrserialrgb` (11) on OUT1=23, OUT2=26, and on-head pin 18
- Analog inputs IN1=34, IN3=32, IN5=35, IN2/IN4 (`input_number`=33/39 in some fields) — ship control axes
- Capacitive touch TP2=14 — single touch event (likely fire / start)
- `timer_every` × 1 (period=10 ms) — physics tick
- `math_single` × 42 — likely sin/cos/sqrt for vector math (the heaviest math_single use in this batch)

## Key blocks used
- `main_repeat` — single top loop
- `timer_every` (10 ms) — physics + animation tick
- `math_single` (42×) — sin/cos/abs for projectile vectors
- `screen_drawline` (14) — line-art rendering (ship, lasers, enemies)
- `setserialrgb` (30) / `clrserialrgb` (11) — NeoPixel state indicators
- `read_input` × 6 (IN1, IN2, IN3, IN4, IN5) — multi-axis control
- `static_array_set` (14) / `static_array_get` (24) — enemy/projectile pools
- `repeat_counter` (84×) — frame timing
- `istouchclicked` (TP2=14) — fire / event
- `logic_negate` (6×) — used inside the conditional cascade (unusual to see this many)

## Files in this family
| File | Blocks | Notes |
|---|---|---|
| `xml/ben_tokywarsv2_jan30a.xml` | 1639 | Ben's v2 Jan 30 build (in the Community codes folder). |

## MCP relevance
- The only file in this batch with **heavy `math_single` usage** (42 calls — sin/cos/sqrt) — useful template for vector physics on Tokymaker.
- Demonstrates **OLED line-art rendering** with `screen_drawline` instead of `screen_drawcircle`/sprites.
- Shows **enemy/projectile pools in `static_array`** — 14 sets + 24 gets implies multiple pooled lists.
- Multi-axis control: 6 `read_input` calls (more than TokyTetris) spread across all five IN pins.

## Snippet (most representative)
Pseudo-summary (translated from the file):
```text
main_repeat:
  if timer_every(10 ms):
    ship.angle = math_map(read_input IN1)
    ship.thrust = read_input IN3 > 50
    if ship.thrust:
      ship.vx += cos(ship.angle) * 0.1   # math_single SIN/COS
      ship.vy += sin(ship.angle) * 0.1
    ship.x += vx; ship.y += vy
    if istouchclicked(TP2): spawn_projectile(ship.x, ship.y, ship.angle)
    update_projectiles()        # walk static_array of bullets
    update_enemies()            # walk static_array of enemies
    collision_check()
  clear_screen
  draw_ship()                   # screen_drawline x2-3 for ship outline
  for p in projectiles: screen_drawline(p)
  for e in enemies: screen_drawline(e)
  update_screen
  # NeoPixel HUD (damage bar)
  for i in 1..N: setserialrgb(23, i, damage_color(i))
```
