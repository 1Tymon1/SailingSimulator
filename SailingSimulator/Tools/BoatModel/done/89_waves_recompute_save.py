# Retry of job 87. Finishes job 86: the generator amplitudes are already scaled (max 36.7 cm); rebuild the wave list and save the level.
import unreal, math
BP_CLASS_PATH = "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2.BP_SailingBoat_v2_C"
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = eas.get_all_level_actors()

boats = [a for a in actors if a.get_class().get_path_name() == BP_CLASS_PATH]
assert len(boats) == 1, "boats: %d" % len(boats)
bd = boats[0].get_editor_property("buoyancy_component").get_editor_property("buoyancy_data")
pl = [(round(float(p.get_editor_property("relative_location").z), 1), round(float(p.get_editor_property("radius")), 1)) for p in bd.get_editor_property("pontoons")]
print("level boat pontoons (z, r):", pl, "coef", bd.get_editor_property("buoyancy_coefficient"))
assert pl == [(327.6, 500.0)] * 4

ocean = [a for a in actors if a.get_class().get_name() == "WaterBodyOcean"][0]
waves = ocean.get_editor_property("water_waves")
gen = waves.get_editor_property("gerstner_wave_generator")
def hs():
    lst = waves.get_editor_property("gerstner_waves")
    return 4.0 * math.sqrt(sum(float(w.get_editor_property("amplitude")) ** 2 for w in lst) / 2.0) / 100.0
print("generator amplitude %.2f..%.2f cm; wave list Hs before %.2f m" % (gen.get_editor_property("min_amplitude"), gen.get_editor_property("max_amplitude"), hs()))
assert 36.0 < gen.get_editor_property("max_amplitude") < 37.5, "generator not at the expected size"
waves.modify()
# set_editor_property only notifies when the value changes, so detach and re-attach the same generator;
# each change runs UGerstnerWaterWaves::PostEditChangeProperty -> RecomputeWaves.
waves.set_editor_property("gerstner_wave_generator", None)
waves.set_editor_property("gerstner_wave_generator", gen)
assert waves.get_editor_property("gerstner_wave_generator") == gen, "generator not re-attached"
print("wave list Hs after %.2f m" % hs())
for w in waves.get_editor_property("gerstner_waves"):
    print("  wavelength %.0f cm  amplitude %.1f cm" % (w.get_editor_property("wave_length"), w.get_editor_property("amplitude")))
assert abs(hs() - 2.0) < 0.05, "wave list did not update"
assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level(), "level not saved"
print("level saved. ALL DONE")
