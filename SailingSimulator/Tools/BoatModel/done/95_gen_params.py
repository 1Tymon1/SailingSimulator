# Read-only: all settings of the ocean's wave generator, the wave list with directions, the manager's wave settings and the scenarios.
import unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = eas.get_all_level_actors()
ocean = [a for a in actors if a.get_class().get_name() == "WaterBodyOcean"][0]
waves = ocean.get_editor_property("water_waves")
gen = waves.get_editor_property("gerstner_wave_generator")
for n in ["num_waves", "seed", "randomness", "min_wavelength", "max_wavelength", "wavelength_falloff", "min_amplitude", "max_amplitude",
          "amplitude_falloff", "wind_angle_deg", "direction_angular_spread_deg", "small_wave_steepness", "large_wave_steepness", "steepness_falloff"]:
    print("gen", n, gen.get_editor_property(n))
for w in waves.get_editor_property("gerstner_waves"):
    d = w.get_editor_property("direction")
    print("wave L %.1f A %.2f S %.3f dir %.4f %.4f" % (w.get_editor_property("wave_length"), w.get_editor_property("amplitude"), w.get_editor_property("steepness"), d.x, d.y))
m = [a for a in actors if a.get_class().get_name() == "SailingSimulationManager"][0]
for n in ["scale_waves_with_wind", "waves_full_at_beaufort", "min_wave_scale", "wave_scale_exponent", "align_waves_with_wind", "scenarios"]:
    try:
        print("manager", n, m.get_editor_property(n))
    except Exception as e:
        print("manager", n, "?", str(e)[:80])
b = [a for a in actors if a.get_class().get_name() == "BP_SailingBoat_v2_C"][0]
for n in ["hull_length_cm", "hull_beam_cm", "auto_hull_size_from_pontoons", "wave_roll_gain", "wave_pitch_gain", "max_pitch_deg", "attitude_response", "max_attitude_rate_deg"]:
    print("boat", n, b.get_editor_property(n))
