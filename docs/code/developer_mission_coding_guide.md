# 👩‍💻👨‍💻 Developer Mission Coding Guide – LEGO SPIKE Prime

This document is written for **developers and advanced students** who want to:
- Understand how missions are executed internally
- Write clean, reliable mission code
- Use DriveBot and ArmBot effectively
- Avoid common mistakes in FLL robot programming

This is a **practical coding guide**, not a beginner tutorial.

---

## 1️⃣ Mental Model for Developers

Think of the robot software as **message passing between tasks**:

```
Mission Code  →  Action Requests  →  FSM Executors  →  Motors
```

Key idea:
> Missions never "drive" the robot. They **request actions**.

This separation keeps missions simple and the robot safe.

---

## 2️⃣ Where Mission Code Lives

All mission logic is written in:

```
missions.py
```

You should **only** import and use:
- `drive` (DriveBot instance)
- `arms` (ArmBot instance)

Never import:
- `motor`
- `motor_pair`
- `hub`
- `color_sensor`

Those belong to the control layer.

---

## 3️⃣ Core APIs You Use in Missions

### Posting an Action

```python
action_id = drive.post(
    Action="DriveGyroDistance",
    DistanceMm=300,
    MaxSpeedPercent=55
)
```

Rules:
- Always use **named arguments**
- One action = one clear intent

---

### Waiting for Completion

```python
await drive.wait(action_id)
```

Why this matters:
- Prevents overlapping actions on the same system
- Keeps mission logic deterministic

---

### Parallel Actions (Drive + Arms)

```python
d = drive.post(Action="DriveGyroDistance", DistanceMm=300)
a = arms.post(Action="ArmsMoveTo", LeftArmDeg=90)

await drive.wait(d)
await arms.wait(a)
```

Important:
- Parallelism is allowed **only across subsystems**
- Never post two drive actions at the same time

---

## 4️⃣ Understanding Action Lifecycles

Each action goes through:

```
Queued → Running → Done
```

Handled internally by FSM loops running every ~20 ms.

Timeouts and stall detection can end an action early.

---

## 5️⃣ Common Drive Actions (When to Use What)

### DriveGyroDistance
Use when:
- Accuracy matters
- Long straight drives

Avoid when:
- Very short nudges (<30 mm)

---

### TurnSpin vs TurnPivot

| Action | Best Use |
|------|----------|
| TurnSpin | Open space, precise angle |
| TurnPivot | Tight spaces, near models |

Turn actions report the final drive status after `await drive.wait(id)`.
Check `drive.status(id)` when a mission needs to distinguish `Done` from
`Timeout`, `Stalled`, `WrongDirection`, or `SensorInvalid`.

For competition-accurate turns, prefer relative gyro targets and the precision
settle behavior:

```python
await drive.wait(drive.post(
    Action="TurnSpin",
    TargetYaw="Add:90",
    MaxSpeedPercent=22,
    SettleDeg=0.6,
    SettleMs=100,
    PrecisionNoImproveFinishCycles=2,
    PrecisionNoImproveFinishDeg=1.0
))
```

TurnSpin is usually the best choice for fast accurate heading changes. Use
TurnPivot when the mission needs one side of the robot to sweep around a fixed
wheel. If a turn gets stuck a few degrees from target, tune
`FineMinTurnCommandPercent`; if it bounces after crossing target, tune
`OvershootMaxTurnCommandPercent` or `TurnKd`.

---

### Square-Up Actions

Always prefer:
- `WallSquareUp`
- `LineSquareUpDual`

Instead of:
- Guessing distances
- Hard-coded offsets

---

## 6️⃣ Writing Robust Missions (Patterns)

### Pattern: Align → Act → Retreat

```python
await drive.wait(drive.post(Action="LineSquareUpDual", LineColor="Black"))
await arms.wait(arms.post(Action="ArmsMoveTo", LeftArmDeg=45))
await drive.wait(drive.post(Action="DriveGyroDistance", DistanceMm=-60))
```

---

### Pattern: Drive While Preparing Arms

```python
d = drive.post(Action="DriveGyroDistance", DistanceMm=400)
a = arms.post(Action="ArmsMoveTo", LeftArmDeg=90)

await drive.wait(d)
await arms.wait(a)
```

---

## 7️⃣ Timeouts and Stall Detection (Best Practices)

### Always include timeouts

```python
TimeoutMs=5000
```

Why:
- Prevents deadlocks
- Allows safe recovery

---

### Stall Detection Guidelines

- Enable by default
- Tune only if false triggers occur
- Never disable for competition runs

---

## 8️⃣ Debugging Strategy

### If robot behavior is wrong

1. Check **mission arguments**
2. Check `robot_config.py`
3. Run `CalibrateMode`
4. Reduce speed
5. Add a square-up

---

## 9️⃣ Anti-Patterns (Do NOT Do This)

❌ Posting multiple drive actions at once
```python
drive.post(Action="DriveGyroDistance", DistanceMm=200)
drive.post(Action="TurnSpin", TargetYaw="Add:90")
```

❌ Using sleeps instead of waits
```python
await runloop.sleep_ms(1000)  # WRONG
```

❌ Direct motor calls in missions

---

## 🔟 Designing for Competition Reliability

- Prefer alignment over speed
- Fewer actions > many small actions
- Re-test after battery change
- Keep missions readable

---

## 🧠 Final Advice for Developers

> Clean mission code wins competitions.

- Small functions
- Clear intent
- Named arguments
- Safe defaults

---

_End of Developer Mission Coding Guide_

