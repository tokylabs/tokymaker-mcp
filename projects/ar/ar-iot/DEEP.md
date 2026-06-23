# AR-IoT — Deep Dive

## 1. Overview
Two short AR programs (28 and 25 blocks) that fetch values from the Tokymaker IoT backend and bind them to AR scene objects. They demonstrate the **device-publishes / browser-subscribes** pattern: a separate on-device Tokymaker program writes telemetry to a cloud channel; the AR program (browser-side) reads the same channel each frame and visualises it as text or as a parameter of a 3D model.

## 2. Visual model
- The AR scene is the same as in `ar-experiments`: a flat collection of named objects.
- One or more of those objects has its content/position/colour driven by a remote variable, fetched via `ar_iotplatform_getdata`.
- Typical layout: a text label hovering 2 m in front of the camera reading the live value, optionally with a coloured indicator (green/yellow/red) reacting to thresholds.

## 3. Architecture
```
# init (once)
ar_iotplatform_login(username, password)
ar_text_create("label", "--")
ar_position_3("label", 0, 0.5, -2)

# loop
async_loop:
  v = ar_iotplatform_getdata(channel, key)
  ar_text_update("label", v)
  if v > threshold: ar_set_color("label", red)
```

The login is one-shot at scene start. `getdata` is called every loop iteration — effectively a poll. The Tokymaker IoT backend rate-limits polling, so very fast loops may see stale data even though the call returns.

Meanwhile, a **separate** Tokymaker program — flashed to a board, not in this family — runs `wifi_*` and `iot_publish` style blocks to push values to the same `(channel, key)`. The two programs are loosely coupled by the cloud.

## 4. Block-by-block

### AR_GEG_conference.xml
- `ar_iotplatform_login(...)` at the top.
- Creates a text or model element labelled for a conference demo.
- `async_loop` reads a data point (count, signal, etc.) and updates the label / colour each iteration.
- Uses `colour_picker` to author specific brand colours.

### AR_pomodoro.xml
- Same login pattern.
- Creates a timer-display element.
- Fetches remote pomodoro state (running, break, time-remaining) — the actual timer probably runs on a Tokymaker board (using `clock-timer` family blocks) and publishes its state.
- AR side: text label shows minutes:seconds; colour switches between work and break.

## 5. Hardware / runtime stack
- **Browser** runs the AR program; uses webcam.
- **Wi-Fi** must reach the Tokymaker IoT backend from the browser's network.
- **IoT account** with the channel/key configured.
- **Optional device-side publisher**: a Tokymaker board running a program with `wifi_*` + `iot_publish` (see `iot/` family) feeding telemetry into the same channel.

If any of these is missing, `ar_iotplatform_getdata` returns null/empty and the AR label shows the placeholder.

## 6. Patterns demonstrated
- **Auth-then-poll**: one-shot `login`, repeated `getdata` in `async_loop`.
- **Remote → AR binding**: a numeric IoT value becomes a text label, a model scale, or a colour.
- **Threshold colouring**: `if value > t: red / else: green` — visual alarm in AR.
- **Decoupled publisher/subscriber**: the AR program doesn't know which board produced the data; only the channel/key matters.
- **Browser-side networking**: HTTP/MQTT calls originate from the browser, not the ESP — this is the only Tokymaker family where networking happens browser-side.

## 7. Gotchas
- **AR is browser-only** — same as `ar-experiments`. The "AR-IoT" name might mislead — neither AR nor IoT here runs on the Tokymaker board.
- **Wi-Fi credentials**: the AR program needs to log in to the IoT platform. The device that *publishes* needs Wi-Fi setup too. Two separate Wi-Fi-capable environments.
- **Polling latency**: `ar_iotplatform_getdata` is typically polled per loop iteration but backend latency (HTTP round-trip) is 200-500 ms. The displayed value lags real device state by at least this.
- **Stale data on dropped publish**: if the device-side publisher stops, `getdata` returns the last value forever. Add a freshness check (timestamp) for robustness.
- **`login` failure**: if credentials are wrong, subsequent `getdata` calls return null. The error is not loud — the AR label just stays at its initial placeholder.
- **Tokymaker IoT account is needed**: without it, this family cannot run at all.
- **CORS / browser policy**: some browsers block HTTP from `file://` AR pages — the AR app must be served from the Tokymaker domain.

## 8. MCP authoring guidance — new AR-IoT scene
1. **Provision the channel** on the Tokymaker IoT backend (via the platform UI or a separate program).
2. **Device side**: write a small Tokymaker board program: `wifi_connect`, `iot_login`, `iot_publish(channel, key, value)` in `main_repeat`. Flash to a board.
3. **AR side**:
   - `ar_iotplatform_login(...)`.
   - Create AR scene objects: text labels, primitives, or 3D models.
   - `async_loop`: `v = ar_iotplatform_getdata(channel, key)`; `ar_text_update("label", v)`; conditional `ar_set_color` / `ar_scale_3`.
4. Run both: the board publishes; open the AR app and the value appears live.

For *control* (browser → device), you'd publish from AR via a hypothetical `ar_iotplatform_setdata` (verify exact block name in `block-dictionary.md`) and have the board subscribe.

## 9. Variants table
| Variant | File | Notes |
|---------|------|-------|
| GEG conference demo | `ar_geg_conference.xml` | Branded label/visualization |
| AR pomodoro | `ar_pomodoro.xml` | Remote-state timer display |

## 10. Representative XML snippet
```xml
<block type="ar_iotplatform_login"> … </block>
<block type="ar_text_create">
  <value name="NAME"><block type="text"><field name="TEXT">temp</field></block></value>
  <value name="VALUE"><block type="text"><field name="TEXT">--</field></block></value>
</block>
<block type="async_loop">
  <statement name="DO">
    <block type="variables_set">
      <field name="VAR">v</field>
      <value name="VALUE"><block type="ar_iotplatform_getdata">
        <value name="CHANNEL"><block type="text"><field name="TEXT">greenhouse</field></block></value>
        <value name="KEY"><block type="text"><field name="TEXT">temperature</field></block></value>
      </block></value>
    </block>
    <next><block type="ar_text_update">
      <value name="NAME"><block type="text"><field name="TEXT">temp</field></block></value>
      <value name="VALUE"><block type="variables_get"><field name="VAR">v</field></block></value>
    </block></next>
  </statement>
</block>
```
