# LLM-Agent Rotation Game
**Topic:** iot · **Secondary:** ai-agent, educational-basics · **Complexity:** basic · **Author(s):** NLCMeetup · **Files:** 1 XML + 5 agent artifacts

## Objective
The first end-to-end validated example of an **LLM-controllable Tokymaker program**. An 11-block Blockly program reads the rotation sensor (IN1/pin 34), publishes it to the browser via `webApp_send`, and receives a `Red` value back from the browser via `webApp_receive` that drives the on-head NeoPixel (pin 18, idx 1). The companion `agent/` folder contains the **Gemini-authored** asteroid-dodger webapp generated from a one-paragraph prompt, plus a 2-class Teachable Machine model bundle (Green/Purple). This family is the **canonical scaffold** every future LLM-controllable program should clone — it is the minimum viable bridge between a Tokymaker board, a generated webapp, and a browser-side ML model. (src: `projects/iot/llm-agent-rotation-game/xml/rotation-game.xml`; verified: validated-facts.md §"BLE frames" and §"Variable-to-slot mapping".)

## Hardware required
- Rotation sensor (analog) on **IN1 / GPIO 34** (`read_input(34)`)
- On-head NeoPixel on **GPIO 18**, index **1** (`setserialrgb(18, ...)` with index=1)
- Optional: webcam (when the Teachable Machine model is wired into the webapp)

## Key blocks used
`webApp_design`, `webApp_send`, `webApp_receive`, `main_repeat`, `variables_set`, `read_input`, `setserialrgb`

## Files in this family
| file | purpose |
|---|---|
| `xml/rotation-game.xml` | 11-block Tokymaker program: sensor → `webApp_send` → `webApp_receive` → NeoPixel actuator. Folder field is `"NLCMeetup"`, linking the program to the agent bundle on disk. |
| `agent/prompt.txt` | The 1-paragraph user brief fed to `/api/webapp-generate`. Declares the game mechanic, sensor source, and actuator semantics. |
| `agent/index.html` | The Gemini-authored webapp (≈13 KB). Embeds the TokyBridge BroadcastChannel client, an asteroid-dodger game using the rotation sensor as the spaceship X axis, and a manual slider that writes to the `Red` actuator. |
| `agent/metadata.json` | Teachable Machine model meta — 2 classes (`Green`, `Purple`), 224×224 input, TM v1.0, TF.js 4.22.0, created 2026-05-10. |
| `agent/model.json` | TF.js graph definition (1.4 KB). |
| `agent/weights.bin` | ML weight tensor (5 MB binary). |

## MCP relevance
This is **THE canonical template** the MCP must clone whenever a user says "make my Tokymaker LLM-controllable to do X." The pattern it teaches:

1. Put a `webApp_design` block at the top with a stable `FOLDER_BTN` value — that string is the on-disk folder name where the agent bundle lives.
2. Inside `main_repeat`, declare one `webApp_send` per **observable** and one `webApp_receive` per **controllable parameter** (cap of 3).
3. Wire each `webApp_receive` variable into a concrete actuator block (NeoPixel channel, motor speed, servo angle, …).
4. The generated webapp listens on `BroadcastChannel('tokymaker-webapp')` and exchanges `{type:'data',…}` and `{type:'send',…}` messages with the editor tab, which relays them as funcId `0x81`/`0x83` frames on Profile B characteristic `0xEE01`.

It also documents a **runtime mutex** the rest of the corpus had not surfaced: an editor-pinned comment on the `webApp_design` block warns that **Web App and Gamepad cannot be used at the same time** because both clients write the same BLE characteristic — see `hardware-map.md` §15.

See `DEEP.md` for the full bundle architecture, wire trace, and LLM-controllable-program contract.

## Snippet (≤30 lines)
```xml
<block type="webApp_design" x="342" y="162">
  <field name="FOLDER_BTN">NLCMeetup</field>
  <comment pinned="false">⚠️ Web App and Gamepad cannot be used at the same time. Both share the same BLE channel — using them together will cause conflicts.</comment>
</block>
<block type="main_repeat" x="342" y="234">
  <statement name="repeat_code">
    <block type="variables_set">
      <field name="VAR">rotation</field>
      <value name="VALUE"><block type="read_input"><field name="input_number">34</field></block></value>
      <next>
        <block type="webApp_send">
          <field name="varName">rotation</field><field name="webappId">NLCMeetup</field>
          <next>
            <block type="webApp_receive">
              <field name="varName">Red</field><field name="webappId">NLCMeetup</field>
              <next>
                <block type="setserialrgb">
                  <field name="pin">18</field>
                  <value name="red"><block type="variables_get"><field name="VAR">Red</field></block></value>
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
```
