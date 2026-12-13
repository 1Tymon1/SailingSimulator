# Read-only: buoyancy and physics of the boat (Blueprint and level instance), the ocean waves, the manager's wave settings.
import unreal
eal = unreal.EditorAssetLibrary
BOAT_BP = "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2"

def dump_buoy(tag, bc):
    bd = bc.get_editor_property("buoyancy_data")
    print("%s buoyancy:" % tag)
    for p in ("buoyancy_coefficient", "buoyancy_damp", "buoyancy_damp2", "buoyancy_ramp_min_velocity", "buoyancy_ramp_max_velocity",
              "buoyancy_ramp_max", "max_buoyant_force", "water_shore_push_factor", "water_velocity_strength", "max_water_force",
              "apply_drag_forces_in_water", "drag_coefficient", "drag_coefficient2", "angular_drag_coefficient", "max_drag_speed",
              "center_of_mass_offset", "pontoon_config_mask"):
        try:
            print("   %-28s %s" % (p, bd.get_editor_property(p)))
        except Exception:
            pass
    for i, pt in enumerate(bd.get_editor_property("pontoons")):
        print("   pontoon %d rel %s radius %.1f socket %s center %s" % (i, pt.get_editor_property("relative_location"), pt.get_editor_property("radius"),
              pt.get_editor_property("center_socket"), pt.get_editor_property("use_center_socket")))

bp = eal.load_asset(BOAT_BP)
cdo = unreal.get_default_object(bp.generated_class())
dump_buoy("BLUEPRINT", cdo.get_editor_property("buoyancy_component"))
for p in ("displacement_kg", "main_sail_area_m2", "attitude_inertia_scale", "wave_roll_gain", "wave_pitch_gain", "max_pitch_deg", "level_pontoons",
          "enable_heel_and_pitch", "auto_hull_size_from_pontoons", "hull_length_cm", "hull_beam_cm"):
    try:
        print("BLUEPRINT %-26s %s" % (p, cdo.get_editor_property(p)))
    except Exception as e:
        print("BLUEPRINT %-26s ?" % p)
bm = cdo.get_editor_property("boat_mesh")
bi = bm.get_editor_property("body_instance")
print("BoatMesh: mesh %s simulate %s mass override %s %s linear damp %s angular damp %s gravity %s" % (
    bm.get_editor_property("static_mesh").get_name(), bi.get_editor_property("simulate_physics"), bi.get_editor_property("override_mass"),
    bi.get_editor_property("mass_in_kg_override"), bi.get_editor_property("linear_damping"), bi.get_editor_property("angular_damping"), bi.get_editor_property("enable_gravity")))

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in eas.get_all_level_actors():
    cn = a.get_class().get_name()
    if cn == "BP_SailingBoat_v2_C":
        print("LEVEL boat at", a.get_actor_location(), a.get_actor_rotation(), "scale", a.get_actor_scale3d())
        dump_buoy("LEVEL", a.get_editor_property("buoyancy_component"))
        m = a.get_editor_property("boat_mesh")
        print("LEVEL BoatMesh rel scale", m.get_editor_property("relative_scale3d"), "mesh", m.get_editor_property("static_mesh").get_name())
    if "WaterBody" in cn:
        print("WATER", a.get_name(), cn, "at", a.get_actor_location())
        wbc = a.get_editor_property("water_body_component") if hasattr(a, "get_water_body_component") or True else None
        try:
            waves = a.get_editor_property("water_waves")
        except Exception:
            waves = None
        print("   water_waves:", waves.get_path_name() if waves else None)
        if waves:
            ww = waves.get_editor_property("water_waves") if hasattr(waves, "get_editor_property") else None
            print("   inner:", ww.get_class().get_name() if ww else None)
            try:
                gen = ww.get_editor_property("gerstner_wave_generator")
                print("   generator", gen.get_class().get_name())
                for p in ("num_waves", "seed", "randomness", "min_wavelength", "max_wavelength", "wavelength_falloff", "min_amplitude", "max_amplitude",
                          "amplitude_falloff", "wind_angle_deg", "direction_angular_spread_deg", "small_wave_steepness", "large_wave_steepness", "steepness_falloff"):
                    try:
                        print("      %-28s %s" % (p, gen.get_editor_property(p)))
                    except Exception:
                        pass
            except Exception as e:
                print("   generator ?", e)
            try:
                print("   max wave height", ww.get_max_wave_height())
            except Exception:
                pass
    if cn == "SailingSimulationManager" or "SimulationManager" in cn:
        for p in ("scale_waves_with_wind", "waves_full_at_beaufort", "min_wave_scale", "align_waves_with_wind", "scenarios"):
            try:
                v = a.get_editor_property(p)
                print("MANAGER %-24s %s" % (p, v if p != "scenarios" else [(s.get_editor_property("max_beaufort"), s.get_editor_property("max_heel_deg")) for s in v]))
            except Exception:
                pass
