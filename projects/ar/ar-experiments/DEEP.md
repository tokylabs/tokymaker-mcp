# AR Experiments — Deep Dive

## 1. Overview
Seven small (≤55 block) AR programs that exercise the Tokymaker AR runtime. The runtime is **browser-only** — code is executed by the Tokymaker web app against the user's webcam-augmented canvas, **not** flashed to the ESP. This makes AR a fundamentally different execution model from every other Tokymaker family. The seven files cover text, rotation, primitives, model loading, and a small "bug" / minimal-repro program.

## 2. Visual model — AR scene graph
- The AR scene is a flat collection of **named** objects: text labels, geometric primitives (sphere, box, cylinder, cone), 3D models, and a coordinate-axis debug helper.
- Every object has a string handle (e.g. `"cube"`, `"label"`, `"leo"`). Create blocks register the handle; subsequent transform / colour / show-hide blocks address the object by that same string.
- Each object has three transforms (position, rotation, scale) and a colour. The scene is rendered behind/over the camera frame at 60 FPS by the browser.
- The user's "camera" is the device camera; movement in physical space appears as movement of the world relative to the scene origin.

## 3. Architecture
A typical AR program has three regions:

**Init (runs once)** — at the top of the Blockly workspace, before any loop. Sets up scene objects: `ar_text_create("label", "Hello")`, `ar_model_create("leo")`, `ar_position_set(...)`, `ar_set_color(...)`, optionally `ar_showhide_axes(true)` for debugging.

**`async_loop` (runs continuously in the browser)** — the AR equivalent of `main_repeat`. Inside: read state (counters, time), call `ar_*_update(...)` and `ar_position/rotation/scale_set(...)` to evolve the scene.

**Termination** — `ar_remove("handle")` deletes a scene object. Useful for "boss spawns in / boss dies" choreography.

```
# init
ar_text_create("counter", "0")
ar_position_set("counter", 0, 0.5, -2)

# loop
async_loop:
  count = count + 1
  ar_text_update("counter", str(count))
```

## 4. Block-by-block walkthrough

### text.xml — counter label
- `ar_text_create("count", "0")` registers a text object.
- `ar_position_set("count", 0, 0, -2)` places it 2 m in front of the camera.
- `async_loop`: `variables_set count, count + 1`; `ar_text_update("count", text_join("count: ", count))`.

### ar-test-rotation.xml — rotating primitive
- Create a sphere or box.
- `async_loop`: `angle = angle + 1`; `ar_rotation_set("obj", angle, 0, 0)`.
- Visual: the primitive spins around the X axis in front of the camera.

### tests_ar_models_models.xml — load 3D models
- `ar_model_create("model_name", "model_id_or_url")` (or with the Tokymaker model-picker).
- `ar_position_3(handle, x, y, z)` (vector form).
- `ar_scale_3(handle, sx, sy, sz)`.
- Test how multiple models render concurrently.

### ar_leo_v2.xml — single named model
- Minimal: create "leo" model, set position/scale, rotate slowly in `async_loop`.

### bugar.xml — minimal repro
- 20 blocks, root-authored. Likely a minimum-failure repro for an early-runtime bug. Functionally similar to a "Hello AR" with a single primitive.

## 5. Hardware wiring
- **None.** AR runs in the browser only. No flashing, no serial port, no on-board peripherals.
- The board's accelerometer/buttons/microphone cannot be read from inside `async_loop` (they aren't connected to the browser runtime).
- To bridge on-device sensors into AR, you need AR-IoT — see the `ar-iot` family.

## 6. Patterns demonstrated
- **Create-once / update-each-frame**: object handle stays constant; the update block mutates content (text string, geometry parameters).
- **Vector transform** via `ar_position_3` / `ar_rotation_3` / `ar_scale_3` (three args) vs scalar `*_set` form.
- **`async_loop`** as the AR equivalent of `main_repeat` — non-blocking, runs every browser animation frame.
- **String handles as object identity** — the entire AR API is "by name". Misspelling a handle silently creates a second object.
- **Debug axes** — `ar_showhide_axes(true)` overlays X/Y/Z gizmo on every object; essential while authoring.
- **Removal** — `ar_remove("handle")` deletes the object; subsequent updates with that name create a fresh one.

## 7. Gotchas
- **AR is browser-only, NOT flashed.** This is the headline. You cannot ship an AR experience on the Tokymaker hardware standalone. You run the Tokymaker web app and it executes the AR program on whatever camera-equipped device runs the browser.
- **Object handles are strings, and creation is implicit on first update in some firmwares.** Best practice: explicit `*_create` first, then `*_update` inside the loop.
- **Position units are metres** in AR-world space, with z-negative going *into* the scene (away from the camera). Position objects at z ≈ -1 to -3 to keep them visible.
- **Rotations are degrees** (in the Tokymaker dialect; double-check via `block-dictionary.md`).
- **`async_loop` does not block** like `main_repeat` does on the board. Long synchronous work inside it stalls the browser frame.
- **Scale is multiplicative**, not absolute; very small models may need scale > 1, very large ones < 1.
- **Colour blocks may not affect 3D-model textures** — `ar_set_color` typically only tints untextured primitives. Models with built-in materials keep their textures.
- **No on-board sensors** — to drive AR with the Tokymaker microphone or accelerometer, you must use AR-IoT.

## 8. MCP authoring guidance — new AR scene
1. **Init**: for each object you want, call one `ar_*_create("handle", …)`. Optionally `ar_showhide_axes(true)` while debugging.
2. **Place**: `ar_position_3(handle, x, y, z)` — start at `(0, 0, -2)` to be 2 m in front.
3. **Style**: `ar_set_color(handle, colour)`; `ar_scale_3(handle, …)`.
4. **Animate**: `async_loop` with a counter / time variable feeding `*_set` / `*_update` calls.
5. **Composition**: multiple objects → multiple handles. Keep handle naming systematic (`enemy_1`, `enemy_2`, …) for procedural generation.

## 9. Variants table
| Variant | File | Notes |
|---------|------|-------|
| Text counter | `text.xml` | `ar_text_update` per frame |
| Text smoke test | `test_text.xml` | Static text |
| 3D models | `tests_ar_models_models.xml` | Multi-model composition |
| Generic AR exercise | `artest.xml` | — |
| Rotation demo | `ar-test-rotation.xml` | Continuous rotation in loop |
| Bug repro | `bugar.xml` | Minimal |
| Leo model | `ar_leo_v2.xml` | Named model + small animation |

## 10. Representative XML snippet
```xml
<block type="ar_text_create">
  <value name="NAME"><block type="text"><field name="TEXT">counter</field></block></value>
  <value name="VALUE"><block type="text"><field name="TEXT">0</field></block></value>
  <next><block type="async_loop">
    <statement name="DO">
      <block type="math_change">
        <field name="VAR">count</field>
        <value name="DELTA"><block type="math_number"><field name="NUM">1</field></block></value>
      </block>
      <next><block type="ar_text_update">
        <value name="NAME"><block type="text"><field name="TEXT">counter</field></block></value>
        <value name="VALUE"><block type="variables_get"><field name="VAR">count</field></block></value>
      </block></next>
    </statement>
  </block></next>
</block>
```
