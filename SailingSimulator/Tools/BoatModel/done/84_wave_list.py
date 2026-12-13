import unreal, math
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ocean = [a for a in eas.get_all_level_actors() if a.get_class().get_name() == "WaterBodyOcean"][0]
waves = ocean.get_editor_property("water_waves")
print("waves object", waves.get_class().get_name())
lst = None
for name in ("gerstner_waves", "GerstnerWaves"):
    try:
        lst = waves.get_editor_property(name)
        break
    except Exception as e:
        err = e
if lst is None:
    print("no wave list:", err)
    print([n for n in dir(waves) if "wave" in n.lower()])
else:
    s2 = 0.0; s1 = 0.0
    for w in lst:
        a = w.get_editor_property("amplitude"); L = w.get_editor_property("wave_length")
        st = w.get_editor_property("steepness"); d = w.get_editor_property("direction")
        T = math.sqrt(2 * math.pi * (L / 100.0) / 9.81)
        print("  wavelength %6.1f m  amplitude %6.1f cm  steepness %.2f  period %.1f s  dir (%.2f, %.2f)" % (L / 100.0, a, st, T, d.x, d.y))
        s2 += a * a; s1 += a
    print("sum of amplitudes %.0f cm, Hs = 4*sqrt(sum a^2 / 2) = %.2f m (at the level's base amplitudes, before the wind scaling)" % (s1, 4 * math.sqrt(s2 / 2) / 100.0))
