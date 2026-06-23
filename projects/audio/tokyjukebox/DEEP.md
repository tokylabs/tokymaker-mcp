# TokyJukebox — Deep Dive

## 1. Overview
TokyJukebox v5 ("Christmas Song", dated 20191221, author **Ben**) is a 1505-block Blockly program that implements a small song-player engine on Tokymaker. A song is encoded as three parallel static arrays — note-pitch, play-length, pause-length — and a `main_repeat` loop walks the arrays one entry at a time at a tempo controlled by an integer beat-counter. The buzzer is driven by `playnote(23, octave, note)`; the OLED prints the song title. The whole project is silent on input — it just plays the hard-coded melody — but its engine is the closest thing to a "Tokymaker tracker" we have on record and is reused by other Ben modules (TokyClock shares many helper-procedure names; SoundFrequencies-Module is its frequency backend).

## 2. Architecture
The program has three logical layers:

1. **Tempo / beat clock.** A single integer `Time_Counter_int` is incremented every `main_repeat` iteration. When it reaches `Time_Counter_Max` it raises `Music1_Beat_bool = true` and resets. No `timer_every` is used — beat cadence is set by `main_repeat`'s native loop rate plus the threshold value. This is unusual for Tokymaker but lets the engine run faster than the 1 ms-resolution `timer_every` minimum.
2. **Song table.** Multiple `static_array_set` blocks (~80 of them) initialise the song. Three parallel arrays hold (a) the pitch encoded as `octave*12 + note`, (b) the play length, (c) the pause length. A "current index" variable `Music1_CurrentCounter_int` walks the arrays.
3. **Playback state machine.** On each true `Music1_Beat_bool`, the engine reads the current row, decomposes the pitch into octave/note (`Music1_Current_Octave`, `Music1_Current_Note`), issues `playnote(23, octave, note)`, advances the counter, and clears the beat flag. The note-length variables (`Note_PlayLength`, `Note_PauseLength`, plus their `_Long` / `_Short` / `_Double` / `_Triple` variants) shape how long the buzzer holds vs rests.

The author also defined three procedures used as plug-points for an audio-backend that lives in the separate `sound-frequencies-module` family:

- `def_ReadFromArray` — generic array-index helper, written so other songs can be loaded without touching the engine.
- `Sound_GetFreq` — stub matching `Sound_GetSoundFrequencies` in the SoundFrequencies module; converts (octave, note) → Hz so the engine can switch from `playnote` to `playtone` if needed.
- `Sound_InterpretValues` — wraps the decomposition `octave = pitch / 12` and `note = pitch % 12`.

## 3. Block-by-block walkthrough (high level)
1. **Variable declarations** (top of XML): `Time_Clicked_bool`, `Time_Counter_int`, `Time_Counter_Max`, `Music1_CurrentCounter_int`, `Music1_Beat_bool`, `Function_Var1/2`, `Function_Out1`, `tempIndex`, `Music1_Current_Octave/Note`, `Music1_Length_Note_int`, `Music1_Length_Pause_int`, `tempVal`, plus several note/pause length presets (`Note_PlayLength`, `Note_PauseLength`, `_Double`, `_Long`, `_Short`, `_Triple`).
2. **Song-table initialisation** (long flat ladder of `static_array_set`): ~80 entries populating the pitch / play-length / pause-length arrays. Pitch values are `octave*12 + note`; `playnote` blocks in the file with `octave=0, note=0` are placeholders inside this init region (no actual playback yet).
3. **Procedure definitions**: `def_ReadFromArray`, `Sound_GetFreq`, `Sound_InterpretValues` (see §2).
4. **Main loop**: tempo tick → on-beat fetch row → decompose → `playnote(23, oct, note)` → bump index. The OLED branch prints title text and uses `screen_settextsize(3)` for the header followed by smaller subtitle lines.

## 4. Hardware wiring
- **OUT 23** → piezo / speaker (only audio output).
- **OLED** on the standard I²C pins → title + status lines.
- No inputs are read in this project. Adding a "play/stop" touch input is trivial — gate the tempo tick on an `istouchclicked` latch.

## 5. Audio/timing model
- **Pitch:** chosen with `playnote(out, octave, note)`. Tokymaker's note numbering is chromatic 0..11 (C..B). The pitch field stored in the array is the integer `octave*12 + note`, so a 16-bit slot suffices for the whole 8-octave range.
- **Tempo:** because the engine uses an integer counter rather than `timer_every`, tempo depends on `main_repeat`'s baseline tick rate (roughly 1 kHz on the ESP-class MCU when the loop body is light). `Time_Counter_Max` is the "ticks per beat" knob.
- **Note vs pause:** every row carries both `Music1_Length_Note_int` and `Music1_Length_Pause_int`. The engine plays the note for `note_length` beats then mutes for `pause_length` beats. Common presets are stored as named variables (`Note_PlayLength_Double`, `Note_PauseLength_Long`, etc.) so the song table can use mnemonics.

## 6. Patterns demonstrated
- **Parallel static_array tables** as a Blockly-friendly substitute for structs.
- **Beat-clock pattern**: counter + threshold + Boolean flag, no `timer_every`.
- **Pitch encoding** as `octave*12 + note` (BCD-style packing into a single integer).
- **Procedure stubs as backend plug-points** (`Sound_GetFreq` / `Sound_InterpretValues` shared with the SoundFrequencies module).
- **`console_print` blocks used as inline comments** — Ben's signature documentation style (also visible in TokyClock and SoundFrequencies-Module).

## 7. Gotchas
- `muteout` is **not** used in this engine; rests are produced by simply not calling `playnote` during pause beats. If you change the engine to use `muteout` for explicit silence, remember the firmware bug: `muteout` compiles to `outTone(pin, 0)` — a zero-frequency PWM, not a true silence — and OUT pins idle below value 60 anyway.
- The tempo clock relies on `main_repeat` raw tick rate. Adding heavy work (e.g. a NeoPixel sweep, OLED redraw of an animated character) inside `main_repeat` will slow the song. Move expensive UI behind a `timer_every` slot.
- `timer_every` IDs 0 and 1 are reserved for Ottoky; this engine reserves no timers, so adding up to 10 more is safe (12-timer cap minus the two Ottoky slots).
- Servos and audio cannot share an OUT pin — pin 23 is committed to the buzzer here.
- The song table is hard-coded inside the XML — replacing the melody means editing ~80 `static_array_set` blocks (or, more practically, generating a new XML programmatically).

## 8. MCP authoring guidance
To adapt this template to a new song:
1. Decide tempo: set `Time_Counter_Max` such that 1 beat ≈ desired sixteenth-note duration.
2. Build three parallel arrays `pitch[]`, `note_len[]`, `pause_len[]`. Encode each pitch as `octave*12 + note` (so middle C = 4*12+0 = 48).
3. Optionally collapse `note_len`/`pause_len` into preset variables (`Note_PlayLength_Double`, etc.) so the table is more compact.
4. Drop in `Sound_GetSoundFrequencies` from the SoundFrequencies-Module family if you want to switch the output to `playtone(23, Hz)` (e.g. for non-equal-tempered pitches the firmware's `outNote` table can't reach).
5. Keep `main_repeat` body lean — the engine's tempo accuracy degrades with extra work in the loop.

For brand-new instrument styles (drums, chords), introduce additional arrays/voices that share the same beat-clock and add a second OUT pin for a second voice (each `playnote`/`playtone` is monophonic per pin).

## 9. Variants table
| File | Variant | Notes |
| --- | --- | --- |
| `xml/tokyjukebox_v5_christmassong_20191221.xml` | v5 / Christmas Song / 2019-12-21 | Only file in the family. ~1505 blocks. |

## 10. Representative XML snippet
```xml
<block type="procedures_defnoreturn">
  <field name="NAME">Sound_InterpretValues</field>
  <statement name="STACK">
    <!-- Music1_Current_Octave = tempVal / 12
         Music1_Current_Note   = tempVal % 12 -->
    <block type="variables_set">
      <field name="VAR">Music1_Current_Octave</field>
      <value name="VALUE">
        <block type="math_arithmetic">
          <field name="OP">DIVIDE</field>
          <value name="A"><block type="variables_get"><field name="VAR">tempVal</field></block></value>
          <value name="B"><block type="math_number"><field name="NUM">12</field></block></value>
        </block>
      </value>
    </block>
  </statement>
</block>

<block type="playnote">
  <field name="output_number">23</field>
  <field name="octave">5</field>
  <field name="note">7</field>
</block>
```
