# Lesson 4 — React to Touch

> **Course:** Tokymaker 101 · **Module 1: First Lights & Sounds** · **~12 min**
> **Distilled from KB family `hello-touch`.**
> **Builds on Lessons 1–3:** you already know lights and loops — now the board
> reacts to *you*.

---

## 🎯 What you'll learn
How to make the Tokymaker **respond to your touch** — press one of its touch
pads and the light changes colour. Your first *interactive* program.

## 🧰 What you need
- Your Tokymaker. The **three touch pads** (TP1, TP2, TP3) and the head light
  are **built in** — nothing to plug in.

## 💡 The big idea
Until now the board followed a fixed script. Real gadgets *listen* and *decide*.
The block that decides is **`if`**:

> **IF** touch pad 1 is pressed → make the light **red**

An `if` only runs its steps *when its question is true.* Three `if`s, one per
pad, and suddenly the board has three different behaviors depending on what you
touch.

One subtle thing: the touch block fires **once per press** (a *click*, like a
doorbell), not continuously while you hold. So a tap = one colour change.

## 🧩 The program
```
repeat forever:
    if touch pad 1 (TP1) clicked → set light RED   (100, 0, 0)
    if touch pad 2 (TP2) clicked → set light GREEN  (0, 100, 0)
    if touch pad 3 (TP3) clicked → set light BLUE   (0, 0, 100)
```

Notice: no `wait` needed — the loop just keeps *checking* the pads as fast as it
can, ready the instant you touch one.

## ▶️ Try it
Say: **"Flash the hello-touch program to my board."** Then touch each pad —
TP1, TP2, TP3 — and watch the head light jump to red, green, then blue.

✅ **Check:** Does each pad set its colour? If nothing happens, make sure you're
touching the metal pads and the board is connected.

## 🙌 Your turn (challenge)
1. **Swap the colours** — make TP1 turn the light *purple* `(100, 0, 100)`.
2. **Add a sound** — make TP1 also *beep* (reuse `play tone` from Lesson 2!).
3. **Make a toggle** — one pad turns the light on, another turns it off.

Ask your assistant: *"In hello-touch, make pad 1 also beep when pressed."*

## 🔁 What just happened
- **`if`** lets the board **decide** — run steps only when something is true.
- **Touch input** is a *click* (once per press), the same idea as a button.
- You combined **input → decision → output** (touch → `if` → light) — the core
  loop of *every* interactive device, from a microwave to a video game.

## 🏆 Module 1 checkpoint
You can now make the Tokymaker **light up, make sound, draw, and react to you** —
the four things every gadget does. Try the **"Touch-a-colour night light"**: it's
exactly `hello-touch`, but now you understand every block in it.

## ➡️ Next
**Module 2 — Inputs & Reactions.** You'll plug in a knob and a sensor so the
board can measure the world: **Lesson 5 — Show a Sensor Value** (`hello-sensor`).
