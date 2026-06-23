# LLM-Agent Rotation Game — Deep Dive

## 1. Overview & teaching goal

This is the **first end-to-end validated example of an LLM-controllable Tokymaker program** in the corpus. It demonstrates the complete loop where a Tokymaker board is the embedded compute, a browser tab runs the auto-generated webapp UI, and a large language model (Gemini, via `/api/webapp-generate`) is the *author* of that webapp from a one-paragraph user prompt. An optional Teachable Machine model is included in the bundle to prove that the **browser-side ML hook is real** even when this particular generated webapp does not yet consume it.

Built by **NLCMeetup** for an in-person LLM-meets-hardware workshop on 2026-05-10 (timestamp on `metadata.json`), the bundle is intentionally minimum-viable: 11 Blockly blocks, 1 sensor, 1 actuator, 1 Gemini-authored webapp, 1 ML model. Every component you need to build an LLM-controllable robot is present and nothing else.

This family is therefore the **scaffold of record** for the MCP: when the user says "make my robot LLM-controllable," the MCP should clone this XML, rename variables, swap the actuator/sensor blocks, and re-run the webapp generator. Nothing more is needed.

(src: bundle creation date in `agent/metadata.json:5`; XML inspected at `xml/rotation-game.xml`.)

## 2. The 6-file bundle architecture

```
┌─────────────────────────────────────────────────────────────────┐
│  Author authors in browser                                      │
│  ┌─────────────────────────┐                                    │
│  │ rotation-game.xml       │  ← user drags blocks (11 of them)  │
│  │  + webApp_design folder │     declares folder = "NLCMeetup"  │
│  │    field = "NLCMeetup"  │                                    │
│  └─────────────────────────┘                                    │
│                ↓                                                │
│  ┌─────────────────────────┐                                    │
│  │ prompt.txt              │  ← user types a Gemini brief in    │
│  │  (user-authored)        │     the popup opened by ✨ Prompt  │
│  └─────────────────────────┘                                    │
│                ↓                                                │
│         click "HTML" button on webApp_design block              │
│                ↓                                                │
│  POST { prompt, workspaceXml } → /api/webapp-generate           │
│                ↓                                                │
│  ┌─────────────────────────┐                                    │
│  │ index.html              │  ← Gemini returns a complete       │
│  │  (Gemini-authored)      │     standalone HTML + JS app       │
│  └─────────────────────────┘                                    │
│                                                                 │
│  Author trains a vision model in Teachable Machine and exports: │
│  ┌─────────────────────────┐                                    │
│  │ metadata.json           │  ← class labels, image size, vers. │
│  │ model.json              │  ← TF.js graph                     │
│  │ weights.bin             │  ← packed weights (5 MB)           │
│  └─────────────────────────┘                                    │
│                                                                 │
│  All six files coexist in /<userhome>/<FOLDER_BTN>/             │
└─────────────────────────────────────────────────────────────────┘
                ↓
┌─────────────────────────────────────────────────────────────────┐
│  Runtime                                                        │
│  Browser tab opens index.html.                                  │
│  BroadcastChannel('tokymaker-webapp') ↔ editor tab.             │
│  Editor tab BLE-bridges to the board on Profile B 0xEE01.       │
│  Board runs the compiled XML inside main_repeat at ~50 ms tick. │
└─────────────────────────────────────────────────────────────────┘
```

The six files split cleanly by **authorship** and **pipeline stage**:

| File | Authored by | Pipeline stage | Purpose |
|---|---|---|---|
| `rotation-game.xml` | Human (drag-drop in editor) | Block authoring | Defines the I/O contract: sensor → send, receive → actuator. |
| `prompt.txt` | Human (typed in popup) | Brief | Describes the desired webapp behaviour in natural language. |
| `index.html` | Gemini via `/api/webapp-generate` | LLM authoring | The browser-side UI + game logic that consumes the I/O contract. |
| `metadata.json` | Teachable Machine export | ML training | Class labels, image size, TM/TFJS versions. |
| `model.json` | Teachable Machine export | ML training | TF.js graph definition. |
| `weights.bin` | Teachable Machine export | ML training | Packed weight tensors. |

The XML and the ML bundle are independent: the XML doesn't know the ML exists, and the ML doesn't know the XML exists. The webapp `index.html` is the **only** place that can pull them together — Gemini decides at generation time whether to wire the ML hook into the game (in this bundle it did not — see §5).

(src: agent-architecture.md §1–§4 for the pipeline; backend-api.md for `/api/webapp-generate`; `02-webapp-ml-engine/` for the ML injection layer.)

## 3. The Tokymaker program (XML walkthrough)

The full XML is 11 blocks. Trimmed and annotated:

```xml
<variables>
  <variable id="…">rotation</variable>   <!-- sensor reading; used -->
  <variable id="…">jump</variable>       <!-- declared, never used -->
  <variable id="…">Red</variable>        <!-- actuator value; used -->
  <variable id="…">Green</variable>      <!-- declared, never used -->
  <variable id="…">Blue</variable>       <!-- declared, never used -->
</variables>

<block type="webApp_design">
  <field name="FOLDER_BTN">NLCMeetup</field>      <!-- ties XML ↔ bundle on disk -->
  <field name="PROMPT_BTN">✨ Prompt</field>
  <field name="HTML_BTN">HTML</field>
  <field name="OPEN_BTN">🖥️ Open</field>
  <comment>⚠️ Web App and Gamepad cannot be used at the same time.
           Both share the same BLE channel — using them together will
           cause conflicts.</comment>                  <!-- RUNTIME MUTEX -->
</block>

<block type="main_repeat">
  <statement name="repeat_code">
    <block type="variables_set"><field name="VAR">rotation</field>
      <value name="VALUE">
        <block type="read_input"><field name="input_number">34</field></block>
      </value>
      <next>
        <block type="webApp_send">
          <field name="varName">rotation</field>            <!-- → 0x83 frame -->
        </block>
      </next>
      <next>
        <block type="webApp_receive">
          <field name="varName">Red</field>                 <!-- slot 0 -->
          <comment>Limitations:
                   • Positive integers only (0–255)
                   • Maximum 3 receive variables per program
                   • Shared with gamepad sliders</comment>
        </block>
      </next>
      <next>
        <block type="setserialrgb">
          <field name="pin">18</field>                      <!-- on-head NeoPixel -->
          <value name="red"><variables_get>Red</variables_get></value>
          <value name="green">0</value><value name="blue">0</value>
          <value name="index">1</value>                     <!-- LED #1 -->
        </block>
      </next>
    </block>
  </statement>
</block>
```

Notes:

- **`webApp_design` block.** The folder field `"NLCMeetup"` is the source of truth for which on-disk folder hosts the agent bundle. The editor uses this string when it serves the bundle from the user's filesystem and when it relays BLE messages tagged with that folder name. Two embedded **`<comment>`** elements surface validated facts in the editor's own voice — see §9.
- **Loop body (4 chained blocks).**
  1. `variables_set rotation = read_input(34)` — pull the analog rotation value (0..100 firmware-side).
  2. `webApp_send "rotation"` — emit a funcId `0x83` BLE frame whose payload identifies the variable by `varName`.
  3. `webApp_receive "Red"` — read slot 0 (only one receive block) into `Red`.
  4. `setserialrgb(18, red=Red, green=0, blue=0, index=1)` — drive the on-head NeoPixel red channel.
- **Variable→slot mapping.** Only `Red` is wired through `webApp_receive`, so slot 0 is `Red`. (verified: validated-facts.md §"Variable-to-slot mapping".)
- **Declared-but-unused variables.** `jump`, `Green`, `Blue` are placeholders. They don't hurt anything, but they don't do anything either — the author probably intended to extend the program. Flag them as `webapp_orphan_variable` info-level. (See `mcp-tool-spec.md` §4.1.)
- **Minimum-viable contract.** 1 `webApp_send` + 1 `webApp_receive` + 1 actuator wire = a complete LLM-controllable program.

(src: `xml/rotation-game.xml`.)

## 4. The user's prompt (prompt.txt verbatim + analysis)

```
Please show the variable rotation variable value in fun and weird ways.
Also, make the classic game of a spaceship that avoids falling asteroids
by moving right and left using the rotation sensor. The moment an
asteroid hits the spaceship then the Output variable Red will turn on =
100, otherwise will be off = 0.
```

What makes this a good Gemini brief:

- **Declares the sensor by name** ("the variable rotation"). Gemini knows which `webApp_send` to subscribe to because the XML it receives names that variable.
- **Declares the actuator semantics quantitatively** ("Red will turn on = 100, otherwise … 0"). Gemini does not need to guess the wire range — the prompt pins it.
- **Declares game mechanics in plain English** (spaceship, falling asteroids, left/right control). Gemini picks the rendering primitives (canvas, rectangle, circle).
- **Declares display intent** ("fun and weird ways"). Gemini adds a progress bar, a word readout, and a coloured square cycling on rotation value.

Anti-patterns the MCP should avoid when ghost-writing prompts:

- Don't leave the wire range unspecified — say "0..255 integer" or "0..100 percent" explicitly.
- Don't reference variable names that aren't actually in the XML's `webApp_send`/`webApp_receive` blocks — Gemini will hallucinate a manifest that the BroadcastChannel relay can't fulfil.
- Don't request behaviour that needs more than 3 actuator slots — the firmware caps `webApp_receive` at 3.

(src: `agent/prompt.txt`; backend-api.md §"webapp-generate".)

## 5. The generated webapp (index.html anatomy)

A 448-line standalone HTML file. Not transcribed; documented structurally.

- **`<head>`.** Inline CSS for cards, range inputs, canvas, game-over overlay. No TF.js or Teachable-Machine import — Gemini chose not to wire the ML model in this generation.
- **TokyBridge script.** Lines 192–222 declare `window.TOKYMAKER_WEBAPP_MANIFEST = { send: [{name:"Red",…}], receive: [{name:"rotation",…}] }` and a `TokyBridge` class that opens `BroadcastChannel('tokymaker-webapp')` and exposes `.send(name,value)` + `.onDataReceived(p)`. (Note the **inversion of vocabulary**: in the manifest, `send` means "browser→device", `receive` means "device→browser" — opposite of the XML block names, which are device-centric. This is a known asymmetry in the contract.)
- **UI scaffold.** Auto-generated by `_buildHtml()` in the editor: one "Device Sensor Data" card per `webApp_send` variable (a numeric readout + a progress bar + a coloured square), one "Device Controls" card per `webApp_receive` variable (a 0..100 range slider).
- **Game logic** (lines 264–448). A `<canvas id="gameCanvas">` 400×400. Per-frame: read `rotation` from the latest `onDataReceived` callback, map to spaceship X. Spawn asteroids every 1000 ms. Per-frame collision check; on hit, `toky.send('Red', 100)` and show GAME OVER overlay. Restart button resets `Red` to 0.
- **DOMContentLoaded.** Hooks the restart button and starts the loop in a paused game-over state.

**Wiring to the BroadcastChannel.**
- Device → browser: every `webApp_send rotation` block in the firmware emits a 0x83 frame; the editor demuxes it and posts `{type:'data', name:'rotation', value: N}` on the channel; `TokyBridge.onDataReceived` runs the game-logic callback.
- Browser → device: when the slider moves or the collision handler runs, `toky.send('Red', V)` posts `{type:'send', name:'Red', value: V, slotId: 0}` on the channel; the editor resolves the name to slot 0 and writes 0x81 [0, V] on 0xEE01.

(src: `agent/index.html` L195–L222 for the TokyBridge, L264–L448 for the game; cross-reference: agent-architecture.md §3 for the BroadcastChannel protocol; `02-webapp-ml-engine/02-buildHtml-template.html` for the UI scaffold.)

## 6. The ML model (Teachable Machine integration)

The bundle ships a fully-trained 2-class image-classification model the webapp could consume:

- **TM version** 1.0, **TF.js** 4.22.0, **image size** 224×224. (src: `agent/metadata.json:2-4`.)
- **Classes:** `Green` and `Purple`. (src: `agent/metadata.json:7-10`.) Likely physical color cards the author shows to a webcam.
- **`model.json`:** TF.js graph definition (1.4 KB).
- **`weights.bin`:** 5 MB packed weights.

The Tokymaker ML engine (documented in `agent-architecture.md` §6 and `02-webapp-ml-engine/01-openApp-and-ML-inject.html`) loads these three files when an ML-enabled webapp opens, runs continuous inference on a hidden `<video>` element, and fires `window.onMLPrediction(label, confidence)` only when:
- Confidence ≥ **0.65**,
- The same class is held for **3 consecutive frames**, and
- A **≥ 250 ms cooldown** has elapsed since the last fire.

**In this bundle the generated `index.html` does NOT import TF.js or hook `window.onMLPrediction`**, so the model is unused at runtime. The model files exist as proof-of-concept — they demonstrate that the ML pipeline is real (and could be wired by a different prompt). This is a useful finding for the MCP: **the ML model is opt-in per generation**, not automatic. If the user wants ML-driven control, the *prompt* must say so explicitly, or the MCP must post-process the webapp to inject the hook.

(src: `agent/metadata.json`; cross-reference: agent-architecture.md §6.)

## 7. Wire-level trace (one perceive→think→act cycle)

A single 50 ms tick of `main_repeat`:

**Sensor: rotation → browser.**
1. Device: `read_input(34)` returns an int 0..100.
2. Device: `variables_set rotation = <value>` assigns the variable.
3. Device: `webApp_send "rotation"` calls the firmware emit helper, which frames `[0x83, "rotation", value]` on characteristic `0xEE01` of Profile B service `0x00EE`. (verified: validated-facts.md §"BLE frames".)
4. Editor tab: BLE notify handler calls `demuxWebAppFrames`, which posts `{type:'data', name:'rotation', value}` on `BroadcastChannel('tokymaker-webapp')`. (src: agent-architecture.md §3.1.)
5. Webapp tab: `TokyBridge.onDataReceived({name:'rotation', value})` is invoked; the game-logic callback updates `spaceshipX = (value / 100) * (canvas.width - spaceshipWidth)`.

**Actuator: browser → device.**
1. Webapp: collision-detect → `toky.send('Red', 100)`.
2. Webapp: `TokyBridge.send` resolves the name in `manifest.send` to slot 0 and posts `{type:'send', name:'Red', value:100, slotId:0}` on the channel.
3. Editor tab: receives the message, looks up `Red` in `_getBlocksByType('webApp_receive')` in document order, confirms slot 0, frames `[0x81, 0, 100]` on `0xEE01`. (src: `04-blockly-blocks/01-webApp-send-receive.js`; verified: validated-facts.md §"Variable-to-slot mapping".)
4. Device: next pass through the BLE write handler calls the gamepad-slider firmware path → `_slider[0] = 100`.
5. Device: next `main_repeat` tick: `webApp_receive "Red"` translates to `Red = getSlider(0)` → `Red = 100`. (src: `blocks.json` L82 generator.)
6. Device: `setserialrgb(18, red=100, green=0, blue=0, index=1)` lights the on-head NeoPixel red.

**Latency.** ~50 ms per loop tick + 1 BLE round-trip + 1 BroadcastChannel hop. End-to-end < 100 ms typical. The game's apparent latency is dominated by the 50 ms main-loop period and Gemini's 1000 ms asteroid spawn interval — the BLE path is not the bottleneck.

(src: agent-architecture.md §3 + §4 for full protocol; hardware-map.md §8 + §15.)

## 8. The LLM-controllable program contract (canonical)

Distilled from this example. The MCP must enforce all five points when authoring or validating an LLM-controllable program.

1. **Declare your I/O surface explicitly.**
   - At least one `webApp_send` block per observable (sensor reading, internal state value, score, etc.).
   - At least one `webApp_receive` block per controllable parameter (motor speed, servo angle, LED brightness, …).
2. **Respect the cap.** Maximum **3** `webApp_receive` blocks per program (`REMOTE_SLIDER_NUM = 3`). The validator check is `webapp_receive_overcap` (error).
3. **Document order is the slot index.** First `webApp_receive` → slot 0, second → slot 1, third → slot 2. Reordering reorders slots silently. Recommendation: **never reorder receive blocks once shipped** — the agent's name→slot table on the browser side will desynchronise.
4. **Each `webApp_receive` variable must be wired into a concrete actuator** (NeoPixel channel, motor `output` block, servo `outservo`, OLED text, etc.). Orphan receive variables waste a precious slot — flag with `webapp_orphan_receive` (warning).
5. **Include a `webApp_design` block at the top** with a stable `FOLDER_BTN` value. That string is the on-disk folder hosting `prompt.txt`, `index.html`, and (optionally) the Teachable Machine bundle.
6. **Wrap the entire I/O contract in `main_repeat`** so it cycles every ~50 ms. If you put any of these blocks outside `main_repeat`, they will run once at boot and never again.
7. **Never combine `webApp_*` blocks with `Gamepad*` blocks** in the same program. They share the same BLE characteristic and the same firmware-side slot storage; mixing them produces unpredictable runtime collisions. (See §9 and `hardware-map.md` §15 mutex matrix.)

**Generic scaffold** (clone, rename, swap actuator wire):

```xml
<xml xmlns="http://www.w3.org/1999/xhtml">
  <variables>
    <variable>observable_name</variable>
    <variable>controllable_name</variable>
  </variables>
  <block type="webApp_design">
    <field name="FOLDER_BTN">YOUR_FOLDER_NAME</field>
  </block>
  <block type="main_repeat">
    <statement name="repeat_code">
      <block type="variables_set">
        <field name="VAR">observable_name</field>
        <value name="VALUE"><block type="read_input"><field name="input_number">34</field></block></value>
        <next>
          <block type="webApp_send">
            <field name="varName">observable_name</field>
            <next>
              <block type="webApp_receive">
                <field name="varName">controllable_name</field>
                <next>
                  <!-- SWAP THIS for your actuator block -->
                  <block type="setserialrgb">
                    <field name="pin">18</field>
                    <value name="red"><block type="variables_get"><field name="VAR">controllable_name</field></block></value>
                    <value name="green"><block type="math_number"><field name="NUM">0</field></block></value>
                    <value name="blue"><block type="math_number"><field name="NUM">0</field></block></value>
                    <value name="index"><block type="math_number"><field name="NUM">1</field></block></value>
                  </block>
                </next>
              </block>
            </next>
          </block>
        </next>
      </block>
    </statement>
  </block>
</xml>
```

## 9. Gotchas / validation rules for the MCP

- **Web App ↔ Gamepad runtime mutex.** The editor pins a `<comment>` on every `webApp_design` block stating "Web App and Gamepad cannot be used at the same time. Both share the same BLE channel — using them together will cause conflicts." (src: embedded comment in `xml/rotation-game.xml` L1–4.) This is **stronger than the slot-aliasing mutex** already documented in `hardware-map.md` §15: even if you only use 1 gamepad slider and 0 webapp receives, the BLE writes from the two clients race for the single 0xEE01 characteristic. Add a validator check `webapp_gamepad_runtime_conflict` (error severity) that rejects any program mixing `webApp_*` and `Gamepad*` block IDs. (See `mcp-tool-spec.md` §4.1.)
- **Document-order fragility.** Reordering `webApp_receive` blocks in the editor silently re-numbers the slots. The agent's `manifest.send`/`manifest.receive` tables (baked into `index.html` at generation time) hard-code the names but **resolve to slot indices at runtime** via the editor's scan order. If the author swaps two receive blocks after shipping, the agent's "Red" → slot 0 mapping breaks silently. Recommend: stable variable IDs (Blockly auto-assigns these) and a documented "do not reorder" rule. Already covered by `webapp_slot_drift_warning` in `mcp-tool-spec.md` §4.1.
- **3-receive cap.** Hard. Editor accepts more blocks but only the first 3 are addressable from the browser. Already covered by `webapp_receive_overcap` (error).
- **Declared-but-unused variables.** The example declares `jump`, `Green`, `Blue` and never reads them. Harmless but wasteful and confusing. Flag with `webapp_orphan_variable` (info).
- **ML hook is opt-in per generation.** Don't assume the presence of `model.json` + `weights.bin` means the webapp uses them. Gemini decides at `/api/webapp-generate` time whether to inject the TF.js + `tmImage.load` boilerplate. The MCP should either (a) include explicit "use the ML model" language in the prompt, or (b) post-process the returned HTML to inject the hook.
- **Slot 0 is shared with `GamepadSliderInput(SliderA=0)`.** Even reading slider 0 with the gamepad block in a webapp-controlled program will return the most recent webapp write — *or* the most recent gamepad write — whichever was last. Don't mix.

## 10. MCP authoring guidance

When the user says **"Make my robot LLM-controllable to do X"**, the MCP's response should be:

1. **Clone this program** as the starting scaffold (`xml/rotation-game.xml`).
2. **Rename variables** to match the user's domain. e.g. `rotation` → `temperature`, `Red` → `motor_speed`. Update both the `<variables>` block and every `<field name="VAR">` / `<field name="varName">` reference.
3. **Swap the actuator wiring.** Replace `setserialrgb` with the user's actuator block (e.g. `output` on a motor pin, `outservo` on a servo pin, `print_screen` on the OLED).
4. **Pick a folder name** for the agent bundle (the `FOLDER_BTN` field on `webApp_design`). Use a slug derived from the user's project name.
5. **Compose a Gemini prompt** describing the desired behaviour. Follow the style of `agent/prompt.txt`: name the variable, declare the wire range, declare the game/UX mechanic, declare the actuator semantics quantitatively.
6. **POST prompt + XML** to `/api/webapp-generate` to obtain `index.html`.
7. **Optional: train a Teachable Machine model** if the application is vision-based. Drop `metadata.json`, `model.json`, `weights.bin` into the folder. Make sure the prompt mentions "use the trained vision model" so Gemini wires the hook.
8. **Save the bundle locally** in the folder named in step 4.
9. **Compile + upload the Tokymaker program** via the standard `/sendCode` → `/getHex` → BLE-upload flow (see `pipeline.md`).
10. **User opens the webapp** in a second browser tab. The editor tab relays BroadcastChannel ↔ BLE. The board runs the program; the ML model (if wired) runs the vision pipeline; everything ticks at ~50 ms.

## 11. Variants & related families

This family stands alone as the **LLM-agent / webapp template family**. Cross-references:

- [`iot/mini-iot-projects-to-start/`](../mini-iot-projects-to-start/) — the broader IoT starter sampler, useful for swapping in MQTT instead of webapp transport.
- [`iot/iot-tim/`](../iot-tim/) — minimal publish-only IoT family. Compare its `iotplatform_publish` cadence with this family's `webApp_send` cadence.
- [`controllers/ottoky-control-gamepad/`](../../controllers/ottoky-control-gamepad/) — the canonical gamepad family. Note its `GamepadSliderInput` use — this is **exactly** what you cannot combine with `webApp_*`.
- `agent-architecture.md` (root) — the synthesis of the full webapp + agent pipeline. Read alongside this DEEP for the protocol-level details.
- `validated-facts.md` (root) — the one-line fact checklist this DEEP cross-references throughout.

## 12. Representative XML snippet

The complete program is short enough to paste in full (cleaned and re-indented):

```xml
<xml xmlns="http://www.w3.org/1999/xhtml">
  <variables>
    <variable id="Nb542/g^:Wfj_hc5CI@N">rotation</variable>
    <variable id="qK9vA]R3jLN?ZG=]BRnS">jump</variable>
    <variable id="Vna=fwrZdS8YyzZunhje">Red</variable>
    <variable id="ZVrr!y[0$l*bdL+IyCB0">Green</variable>
    <variable id="UO7?v)lP/hEnF?38O?j`">Blue</variable>
  </variables>

  <block type="webApp_design" x="342" y="162">
    <field name="FOLDER_BTN">NLCMeetup</field>
    <field name="PROMPT_BTN">✨ Prompt</field>
    <field name="HTML_BTN">HTML</field>
    <field name="OPEN_BTN">🖥️ Open</field>
    <comment pinned="false" h="80" w="160">⚠️ Heads up:

Web App and Gamepad cannot be used at the same time. Both share the same BLE channel — using them together will cause conflicts.

Use one or the other in your program.</comment>
  </block>

  <block type="main_repeat" x="342" y="234">
    <statement name="repeat_code">
      <block type="variables_set">
        <field name="VAR" id="Nb542/g^:Wfj_hc5CI@N">rotation</field>
        <value name="VALUE">
          <block type="read_input"><field name="input_number">34</field></block>
        </value>
        <next>
          <block type="webApp_send">
            <field name="varName">Nb542/g^:Wfj_hc5CI@N</field>
            <field name="webappId">NLCMeetup</field>
            <next>
              <block type="webApp_receive">
                <field name="varName">Vna=fwrZdS8YyzZunhje</field>
                <field name="webappId">NLCMeetup</field>
                <comment pinned="false" h="80" w="160">Limitations:
• Positive integers only (0–255)
• Maximum 3 receive variables per program
• Shared with gamepad sliders</comment>
                <next>
                  <block type="setserialrgb">
                    <field name="pin">18</field>
                    <value name="red"><block type="variables_get"><field name="VAR" id="Vna=fwrZdS8YyzZunhje">Red</field></block></value>
                    <value name="green"><block type="math_number"><field name="NUM">0</field></block></value>
                    <value name="blue"><block type="math_number"><field name="NUM">0</field></block></value>
                    <value name="index"><block type="math_number"><field name="NUM">1</field></block></value>
                  </block>
                </next>
              </block>
            </next>
          </block>
        </next>
      </block>
    </statement>
  </block>
</xml>
```

Caption: the full 11-block rotation-game program. Note how the `webApp_send`/`webApp_receive` pair frames a single, complete I/O contract; the `setserialrgb` is the only actuator wire. Variable IDs (the `Nb542/…` strings) are Blockly-stable and survive reorderings — but the **slot index** that the browser sees is determined by **document order of `webApp_receive` blocks**, not by the variable ID, so reordering still breaks the contract.

(src: `xml/rotation-game.xml`.)
