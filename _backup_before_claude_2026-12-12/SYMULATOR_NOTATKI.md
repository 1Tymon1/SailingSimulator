# Sailing simulator: state of the code and how to run it

Written on 2026-11-11 after the second working session. Nothing below has been compiled or run yet:
the code was checked line by line against the Unreal Engine 5.7 headers, but the first build and the
first Play are the real test.

## Rebuild and start

1. Close the Unreal Editor.
2. Double-click `SailingSimulator/SailingSimulator.uproject` and answer Yes to the rebuild question
   (or open `SailingSimulator.sln`, configuration Development Editor / Win64, build `SailingSimulator`).
3. If the build fails, the errors are in `SailingSimulator/Saved/Logs/SailingSimulator.log`.

Desktop test: press Play. Headset test: SteamVR running and set as the OpenXR runtime, then Play > VR Preview.

## What happens after Play

- The boat drops onto the water and settles for 8 seconds, then time stops (INTRO).
- The operator picks a scenario (1, 2, 3) and starts it with Enter.
- The wind grows from zero to the scenario maximum over 5 minutes; the scenario ends after 12 minutes.

| Scenario | Max wind | Max heel |
|---|---|---|
| SCN_001 (key 1) | 2 B | 10 deg |
| SCN_002 (key 2) | 4 B | 20 deg |
| SCN_003 (key 3) | 5 B | 30 deg |

## Keys

Operator: `1` `2` `3` scenario, `Enter` start / resume, `P` pause, `Backspace` emergency stop,
`+` `-` wind (0.5 B per press), `PgUp` `PgDn` volume, `C` connect the sphere, `H` status text, `F3` debug lines.

Desktop stand-ins for the controller: mouse = pointer (middle of the screen), hold left button = trigger,
`Q` or `M` = menu button. While holding the wheel move the mouse left / right; while holding a sheet
handle move it up / down. Arrow keys: left / right rudder, up / down both sheets. `WASD` walks.

Headset (HTC Vive Pro wand, either hand): trigger = grab and pick, menu button = radial menu.

## Where things are

- `SailingSimulationManager`: scenarios, wind, intro / pause / stop, volume, wave height.
- `SailingBoat_v2`: sails, rudder, heel and pitch, sheet handles, wind flag.
- `BoatPlayerController`: pointer dot, grabbing, radial menu, operator keys, VR and desktop.
- `SailingRadialMenu`: the four-sector menu in the world.
- `BoatSphereController`: sends the tilt of the deck to the sphere; holds it still outside a running scenario.

## Still open

- Never compiled, never run. Heel, sheet handle positions and the sphere axes need tuning on the real setup
  (`BP_SailingBoat_v2` > Sailing / Rig, `BoatSphereController` > Sphere|Motion).
- The yacht model is still the placeholder and about five times larger than an Antila 30.
- No sail geometry, no telltales (any component tagged `WindIndicator` is turned into the wind).
- The scene blur behind the menu uses depth of field and dimming; check that it shows in the headset.
- Earlier versions of the changed files are in `_backup_before_claude_2026-11-11/`.
