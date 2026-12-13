# More dramatic, clearly different seas for the three scenarios.
# Full size (5 B): significant wave height 3.0 m, wavelengths 7-70 m (was 9-90 m, 2.0 m). With the manager's square-law
# scaling this gives about 0.5 m at 2 B, 1.9 m at 4 B and 3.0 m at 5 B. Directions, steepness and wave count unchanged.
import unreal, math
TARGET_HS_M = 3.0
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = eas.get_all_level_actors()
ocean = [a for a in actors if a.get_class().get_name() == "WaterBodyOcean"][0]
waves = ocean.get_editor_property("water_waves")
gen = waves.get_editor_property("gerstner_wave_generator")

def hs():
    lst = waves.get_editor_property("gerstner_waves")
    return 4.0 * math.sqrt(sum(float(w.get_editor_property("amplitude")) ** 2 for w in lst) / 2.0) / 100.0

def recompute():
    # set_editor_property only notifies on a real change: detach and re-attach the generator -> RecomputeWaves
    waves.set_editor_property("gerstner_wave_generator", None)
    waves.set_editor_property("gerstner_wave_generator", gen)
    assert waves.get_editor_property("gerstner_wave_generator") == gen, "generator not re-attached"

print("before: wavelength %.0f..%.0f cm, amplitude %.2f..%.2f cm, Hs %.2f m" % (gen.get_editor_property("min_wavelength"),
      gen.get_editor_property("max_wavelength"), gen.get_editor_property("min_amplitude"), gen.get_editor_property("max_amplitude"), hs()))
ocean.modify(); waves.modify(); gen.modify()
gen.set_editor_property("min_wavelength", 700.0)
gen.set_editor_property("max_wavelength", 7000.0)
f = TARGET_HS_M / hs()
gen.set_editor_property("min_amplitude", float(gen.get_editor_property("min_amplitude")) * f)
gen.set_editor_property("max_amplitude", float(gen.get_editor_property("max_amplitude")) * f)
recompute()
print("after:  wavelength %.0f..%.0f cm, amplitude %.2f..%.2f cm, Hs %.2f m" % (gen.get_editor_property("min_wavelength"),
      gen.get_editor_property("max_wavelength"), gen.get_editor_property("min_amplitude"), gen.get_editor_property("max_amplitude"), hs()))
for w in waves.get_editor_property("gerstner_waves"):
    print("  wavelength %6.0f cm  amplitude %5.1f cm  steepness %.3f" % (w.get_editor_property("wave_length"), w.get_editor_property("amplitude"), w.get_editor_property("steepness")))
assert abs(hs() - TARGET_HS_M) < 0.03, "Hs %.2f" % hs()
assert abs(gen.get_editor_property("max_wavelength") - 7000.0) < 0.1
assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level(), "level not saved"
print("level saved. ALL DONE")
