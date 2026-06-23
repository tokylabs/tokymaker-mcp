# AR Experiments
**Topic:** ar · **Complexity:** intermediate · **Author(s):** AR, root · **Files:** 7

## Objective
Seven small AR demos that exercise the Tokymaker AR runtime — placing text, primitives (sphere/box/cylinder/cone), and 3D models into a browser-rendered AR scene, then animating them via position / rotation / scale / colour blocks.

## Hardware required
- **None on the Tokymaker board.** The AR runtime is **browser-only** — the program executes in the Tokymaker web environment, NOT flashed to the device. Programs run against a camera-augmented canvas in the browser.
- A device with a camera (laptop or phone) and the Tokymaker AR-capable web app.

## Key blocks used (all AR-only)
- Creation: `ar_text_create`, `ar_model_create` (and by extension `ar_sphere_*`, `ar_box_*`, `ar_cylinder_*`, `ar_cone_*` updates).
- Update: `ar_text_update`, `ar_sphere_update`, `ar_box_update`, `ar_model_update`.
- Transform: `ar_position_set`, `ar_position_3`, `ar_rotation_set`, `ar_rotation_3`, `ar_scale_set`, `ar_scale_3`.
- Appearance: `ar_set_color`, `ar_showhide`, `ar_showhide_axes`.
- Removal: `ar_remove`.
- Control flow: `async_loop`, `controls_if`, `math_arithmetic`, `text_join`, `variables_*`.

## Files in this family
| File | Blocks | Author | Demo |
|------|--------|--------|------|
| `xml/text.xml` | 55 | AR | Text creation + update; counter that increments inside scene |
| `xml/test_text.xml` | 43 | AR | Text smoke test |
| `xml/tests_ar_models_models.xml` | 36 | AR | Load + place 3D models |
| `xml/artest.xml` | 24 | AR | Generic AR exercise |
| `xml/ar-test-rotation.xml` | 20 | AR | Continuous rotation around an axis |
| `xml/bugar.xml` | 20 | root | Minimal demo / bug repro |
| `xml/ar_leo_v2.xml` | 19 | AR | "Leo" 3D model demo, v2 |

(Duplicate `AR test rotation (2021_02_27 23_47_17 UTC).xml` was dropped.)

## MCP relevance
This family is **the** reference for AR-block usage on Tokymaker. The key MCP-relevant fact: **AR is browser-only, not a flashable program**. The execution model differs from every other family:
- On-board programs are flashed to the ESP and run on hardware.
- AR programs run in the browser against the user's webcam, never touching the device.

Patterns demonstrated:
- **Create-once, update-each-frame**: `ar_text_create("name", "initial value")` at start; inside `async_loop`, call `ar_text_update("name", new value)`. The string "name" is the scene-object handle.
- **Continuous rotation**: `async_loop` body sets `ar_rotation_set("obj", angle++, 0, 0)` or `ar_rotation_3` for a vector.
- **Scene composition**: multiple primitives + a 3D model placed by absolute position; `ar_showhide` toggles visibility.

## Snippet (concept — rotating cube)
```
ar_box_update("cube")  # create or refresh
ar_position_set("cube", 0, 0, -2)
ar_scale_set("cube", 0.5, 0.5, 0.5)
ar_set_color("cube", red)
async_loop:
  angle = angle + 1
  ar_rotation_set("cube", angle, angle*0.5, 0)
```

See `DEEP.md` for the AR runtime model, the create/update lifecycle, `async_loop` semantics, and authoring a new AR scene.
