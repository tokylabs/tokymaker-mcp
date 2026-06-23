# Sound Frequencies Module — Deep Dive

## 1. Overview
`TokyModules_GetSoundFrequencies_4.2.xml` is one of Ben's "module" files — small library-style Blockly programs intended to be **copied into other projects** rather than run on their own. It exposes one procedure, `Sound_GetSoundFrequencies`, which converts an `(octave, note)` pair into a frequency in Hz and returns it via `Function_Out1`. The file is 739 blocks but mostly comments and the lookup table; the actual logic is a flat ladder of `if (octave == X) and (note == Y) then Function_Out1 = Hz`.

Despite the name "GetSoundFrequencies" hinting at FFT/spectrum analysis, this module **does not analyse sound** — there is no microphone read, no array sampling, no FFT-like binning. It is a pure note→Hz **lookup engine**. Other Ben projects (notably TokyJukebox) reference the same procedure names (`Sound_GetFreq`, `Sound_InterpretValues`) and this module is the canonical implementation.

## 2. Architecture
Single procedure, single input/output convention:

- **Inputs**: `Function_Var1` = octave (1..8), `Function_Var2` = note (1..12, chromatic).
- **Output**: `Function_Out1` = frequency in Hz.

The procedure body is roughly 96 `controls_if` rows (8 octaves × 12 notes); each row matches `Function_Var1 == X and Function_Var2 == Y` and assigns the corresponding Hz constant. The full chromatic scale C1..B8 is covered (33 Hz to 7902 Hz, standard equal-tempered with A4 = 440).

A demo `playnote(23, 4, 9)` at the end plays A4 once on the buzzer to prove the module loads.

## 3. Block-by-block walkthrough (high level)
1. **Variables**: only three — `Function_Var1`, `Function_Var2`, `Function_Out1`. This convention is shared across all of Ben's "Module" files, making them trivially composable: the caller writes the inputs, calls the procedure, reads the output.
2. **Procedure** `Sound_GetSoundFrequencies` (single `procedures_defnoreturn`): the body is the flat lookup ladder.
3. **Inline documentation** via `console_print` + `text` blocks (~102 of them). Each pair holds a one-line `//` comment that documents the lookup, e.g. `// Var1 Octave can be 1~8`, `// Var2 Note be 1~12`, `// Get Freq to play based on Var 1 and 2`. These render in the Tokymaker IDE as serial-console prints but are intended as documentation for whoever re-reads the XML.
4. **Demo**: top-level set of `Function_Var1 = 4`, `Function_Var2 = 10`, call the procedure, then `playnote(23, octave=4, note=9)` — note that the demo `playnote` skips the lookup and goes straight through `playnote` (which has its own internal frequency table). This is a "smoke test" rather than a usage example.

## 4. Hardware wiring
- **OUT 23** → buzzer (only for the smoke-test `playnote`).
- No sensors. As a library, this module is hardware-independent — caller code decides what to do with the Hz value.

## 5. Audio/timing model
- This module produces **frequencies, not notes**. Callers that want microtonal or non-equal-tempered playback feed `Function_Out1` into `playtone(23, Hz)` rather than `playnote`.
- For sampled-audio analysis (true FFT) Tokymaker provides nothing built in; this module is the closest thing in the corpus and it is a lookup table, not a transform. The naming is misleading and worth flagging when MCP suggests "sound frequency" functionality.

## 6. Patterns demonstrated
- **Module convention**: `Function_Var1/2/3` for inputs, `Function_Out1` for the result. Used by TokyJukebox (`Sound_GetFreq`, `Sound_InterpretValues`) and TokyClock (`Function_ReadFromMem_Var1`). Replicating this convention in MCP-generated modules keeps them compatible with Ben's library ecosystem.
- **`console_print` blocks as inline `//` comments**: Tokymaker has no comment block in Blockly, so Ben re-purposed `console_print` for documentation. Cost: each comment is one serial-print at runtime. Benefit: comments survive XML round-trips.
- **Flat conditional ladder** as a stand-in for a 2D lookup table — useful when no map/dict block is available.

## 7. Gotchas
- **The name is misleading**: `TokyModules_GetSoundFrequencies` sounds like an FFT but is a pitch→Hz lookup. Anyone searching for spectrum analysis in this corpus will end up here; flag the limitation.
- **`console_print` runtime cost**: ~100 prints fire on every invocation if left in. Strip them before deploying to a tempo-sensitive project (e.g. TokyJukebox).
- **`muteout` tone-0 bug**: not triggered here (module never calls `muteout`), but downstream callers feeding the Hz into `playtone(pin, Hz)` and then `muteout(pin)` will hit it.
- **OUT pin idle < 60**: irrelevant for tone output; relevant if the downstream caller switches the same pin to analog `output`.
- **Timer slots**: this module uses no `timer_every`, so it leaves all 10 user slots (IDs 2..11) free; 0 and 1 remain Ottoky-reserved.
- **Audio + servo on same OUT**: `playtone` uses the PWM hardware that also drives servos — never share OUT 23 with a servo when this module is in the loop.

## 8. MCP authoring guidance
- **Use this as the canonical pitch→Hz mapping** when generating audio code that needs explicit Hz (e.g. building chord stacks, microtonal sequences, or sweeping `playtone` for theremin-like effects).
- **Embed only when needed**: if the target already uses `playnote` (which has the firmware's own table baked in), this module is redundant — emit `playnote` directly.
- **Strip comments for performance**: drop the `console_print` blocks if the module is included inside a tempo-critical engine like TokyJukebox.
- **Module convention compatibility**: keep the `Function_Var1/2 → Function_Out1` signature when generating sibling modules so they slot into existing Ben projects without renaming variables.

## 9. Variants table
| File | Variant | Notes |
| --- | --- | --- |
| `xml/tokymodules_getsoundfrequencies_4.2.xml` | "4.2" | Only file. ~739 blocks; ~100 are inline `console_print` comments. |

## 10. Representative XML snippet
```xml
<block type="procedures_defnoreturn">
  <field name="NAME">Sound_GetSoundFrequencies</field>
  <statement name="STACK">
    <!-- // Var1 Octave can be 1~8 -->
    <block type="console_print">
      <value name="content"><block type="text"><field name="TEXT">// Var1 Octave can be 1~8</field></block></value>
    </block>
    <!-- if octave==4 and note==10 then Out1 = 440  (A4) -->
    <block type="controls_if">
      <value name="IF0">
        <block type="logic_operation">
          <field name="OP">AND</field>
          <value name="A">
            <block type="logic_compare">
              <field name="OP">EQ</field>
              <value name="A"><block type="variables_get"><field name="VAR">Function_Var1</field></block></value>
              <value name="B"><block type="math_number"><field name="NUM">4</field></block></value>
            </block>
          </value>
          <value name="B">
            <block type="logic_compare">
              <field name="OP">EQ</field>
              <value name="A"><block type="variables_get"><field name="VAR">Function_Var2</field></block></value>
              <value name="B"><block type="math_number"><field name="NUM">10</field></block></value>
            </block>
          </value>
        </block>
      </value>
      <statement name="DO0">
        <block type="variables_set">
          <field name="VAR">Function_Out1</field>
          <value name="VALUE"><block type="math_number"><field name="NUM">440</field></block></value>
        </block>
      </statement>
    </block>
  </statement>
</block>
```
