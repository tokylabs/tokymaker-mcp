# AR-IoT
**Topic:** ar · **Secondary:** iot · **Complexity:** basic · **Author(s):** AR · **Files:** 2

## Objective
Two demos that bind AR scene objects to remote IoT data. `AR_GEG_conference` and `AR_pomodoro` both log into the Tokymaker IoT platform from the browser AR runtime and pipe a remote value into a scene-object update (text label, model state).

## Hardware required
- **Browser + camera + Wi-Fi**, exactly as with `ar-experiments`. The AR runtime is browser-only.
- **An IoT account / data source on the Tokymaker platform** — the demos call `ar_iotplatform_login` and `ar_iotplatform_getdata`. Without credentials, the data fetch returns nothing.
- Optionally, a Tokymaker board elsewhere publishing data to the same IoT account (e.g. a temperature sensor) — this is what makes the "IoT" loop interesting.

## Key blocks used
- `ar_iotplatform_login(username, password, ...)` — authenticate to the Tokymaker IoT backend from the browser AR runtime.
- `ar_iotplatform_getdata(channel, key)` — fetch the current value of a remote variable.
- `ar_text_update("handle", value)` — pipe IoT value into a text label.
- `ar_model_update` / `ar_set_color` / `ar_position_3` / `ar_rotation_3` / `ar_scale_3` — geometry binding.
- `async_loop`, `controls_if`, `text_join`, `colour_picker`.

## Files in this family
| File | Blocks | Author | Demo |
|------|--------|--------|------|
| `xml/ar_geg_conference.xml` | 28 | AR | GEG conference visualization (greenhouse-style or counter) |
| `xml/ar_pomodoro.xml` | 25 | AR | AR pomodoro timer driven by remote state |

## MCP relevance
This is the **bridge between on-device IoT and AR**. The pattern: an on-device Tokymaker program publishes a value (e.g. temperature, work-timer state) to the IoT platform; the AR program logs in, fetches that value each frame, and updates an AR scene object. The user sees the remote data floating in their camera view.

Two execution constraints stack here:
- **AR is browser-only** (inherits from ar-experiments).
- **IoT requires Wi-Fi setup and a valid platform account.** The AR runtime makes the HTTP/MQTT calls from the browser, not from the device.

## Snippet (concept)
```
ar_iotplatform_login(username, password)
ar_text_create("temp", "--")
async_loop:
  v = ar_iotplatform_getdata("greenhouse", "temperature")
  ar_text_update("temp", text_join("Temp: ", v, " C"))
  if v > 30: ar_set_color("temp", red)
  else: ar_set_color("temp", green)
```

See `DEEP.md` for the IoT auth flow, the device-publishes / browser-subscribes pattern, latency/polling considerations, and the dependency stack.
