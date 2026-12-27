# Python Flight Sim

A small keyboard-controlled flight simulator with a first-person view, generated
terrain, a runway, a simple flight model, and a cockpit HUD. It uses Pygame and
does not need the Roblox export.

## Run from VS Code

Open this folder in VS Code, choose **Terminal → New Terminal**, then run:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe flight_sim.py
```

You can also select `.venv` as the Python interpreter and press **Run Python
File** while `flight_sim.py` is open.

## Controls

- **W / S**: increase / decrease throttle
- **Up / Down**: pitch up / down
- **Left / Right**: bank and turn
- **G**: toggle landing gear
- **P**: pause / resume
- **R**: restart after landing or a crash
- **Esc**: quit

Begin on the runway with the landing gear down. Advance the throttle, build
airspeed, then gently pitch up to take off. Keep the aircraft above the terrain.
For a landing, line up with the runway, lower the gear, reduce speed, and use a
gentle descent.

This is a simple game prototype, not a realistic aircraft trainer.
