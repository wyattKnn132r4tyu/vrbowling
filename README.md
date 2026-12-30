# VR Bowling

Native Quest 3 and 3S bowling game, made in Godot 4.7. Real ball specs, oil that breaks down, real pin weights.

- `scripts/` game code. `ball_motion.gd` is the ball physics, `lane.gd` the oil, `pin_deck.gd` the pins, `hand.gd` the throw.
- `data/balls.json` 161 real balls (15 lb numbers) with the page each spec came from. `null` means the source did not list it. Colors are approximate.
- `assets/` generated files. Rebuild them with `tools/` (Python with `bpy`, `numpy`, `pillow`, `pyoidn`).
- `tests/` run with `godot --headless --fixed-fps 144 --path . res://tests/play.tscn -- shots=12`.

Every push builds an APK. Open the run under Actions and download `vrbowling-apk`.

Core shapes in the ball models are guesses. Their mass, RG and differential are solved to match the published specs.
