# Hello Screen — Deep Dive

## Why this family exists

Before `hello-screen`, a fresh LLM asked to "draw a circle on the screen" would
search the knowledge base, find only `advanced`/`complex` families (asteroids,
brickbreaker, fractal, splash — all 100–200 blocks), conclude there was no
simple analogue to clone, and loop indefinitely between `search_families`,
`list_patterns`, and `get_pattern` looking for something smaller that didn't
exist. `hello-screen` is that missing small anchor.

## The exact block tree

Two top-level stacks (this matters — see "Common mistakes"):

```
Stack 1 (runs once, at program start):
  variables_set radius = 1

Stack 2 (main_repeat — the loop):
  clear_screen
  screen_setcursor(x=64, y=32)
  screen_drawcircle(Radius = radius)
  update_screen
  math_change radius += 2
  controls_if (radius GT 30):
      variables_set radius = 1
  delayms(80)
```

Generated C++ (conceptual):

```cpp
int radius = 1;
void setup() { /* screen init injected by generator */ }
void loop() {
    screenClear();
    screenSetCursor(64, 32);
    screenDrawCircle(radius);
    screenUpdate();
    radius += 2;
    if (radius > 30) { radius = 1; }
    delay(80);
}
```

## The coordinate / cursor model

- The OLED is **128 wide × 64 tall**, origin top-left.
- `screen_setcursor(x, y)` sets where the **next** draw primitive anchors.
  `screen_drawcircle` draws its circle **centered on the cursor**, so
  `(64, 32)` puts the circle in the middle of the panel.
- Valid ranges per the block dictionary: x `1–128`, y `1–64`.
- Max radius before the circle clips the top/bottom edge is **~32** (half of
  64). The reset threshold of `30` keeps a small margin.

## Timing

- `delayms(80)` → one frame every 80 ms → ~12 fps. The radius grows by 2 px per
  frame, from 1 to 31 (16 frames), then resets — so one full pulse is ~1.3 s.
- Lower the delay for a faster pulse; raise the `+= 2` for a coarser/faster
  expansion. Both are safe to tune freely.

## Validation + hardware proof

- **Local validate:** 20 blocks, `hardware_modules = [control, display, math]`,
  `estimated_patch_kb ≈ 1.6`, no errors/warnings.
- **Cloud compile:** `/sendCode` → token, `/getHex` → **3964-byte patch**,
  ~1.1 s total.
- **Flash:** `POST /upload` → `bytes_sent: 3964, chunks: 8, retries_used: 0,
  elapsed_ms: 1992`. Confirmed visually on a Tokymaker 5.0 board.

## Common mistakes (why a screen program compiles locally but fails in cloud)

1. **Wrong block-id case.** `screen_drawCircle` (camelCase) does not exist; the
   id is `screen_drawcircle`. A wrong id can pass the local Node generator and
   only blow up at the cloud `/getHex` step with an opaque HTTP 400, because
   the emitted C++ calls a symbol the firmware does not provide.
   **Always confirm with `get_block` before authoring.**
2. **Forgetting `update_screen`.** Every draw goes to an off-screen buffer.
   Without a flush, the panel stays blank and it looks like "nothing works."
3. **Forgetting `clear_screen`.** Skip it and every frame's circle is left on
   the panel, so you get a solid filled blob instead of a moving outline.
4. **Putting `variables_set radius = 1` inside the loop.** Then radius is reset
   every frame and never grows — the circle is frozen at the initial size. The
   init must be its **own top-level stack**, before `main_repeat`.

## Related families
- `art/dvd-bouncer` — moving shape with edge bounce (position state pattern).
- `art/splash` — multi-phase OLED animation with procedural decomposition.
- `games/asteroids`, `games/brickbreaker` — full screen games once you outgrow
  this.
