# Restores realistic floating and wave heights.
#  - BP_SailingBoat_v2 buoyancy back to the setup that floated correctly before commit 495bb48 ("Fix pontoons"):
#    4 pontoons, radius 500 cm, centres at z 327.6 (waterline at -100 in boat space), coefficient 0.05,
#    damping 1000 / 10, and no extra water drag (the sail model has its own hull resistance).
#  - The boat in the level is made to use it (replaced by a fresh copy if its own stored copy does not follow).
#  - Ocean waves (level): all 12 wave amplitudes scaled by one factor so that at full scale (5 Beaufort) the
#    significant wave height is 2.0 m (WMO for 5 B: about 2 m). Wavelengths, directions and steepness are unchanged.
import unreal, math
BOAT_BP = "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2"
BP_CLASS_PATH = BOAT_BP + ".BP_SailingBoat_v2_C"
PONTOONS = [(0.0, -460.0, 327.6), (0.0, 440.0, 327.6), (-160.0, -10.0, 327.6), (160.0, -10.0, 327.6)]
RADIUS = 500.0
TARGET_HS_M = 2.0
eal = unreal.EditorAssetLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

class Abort(Exception):
    pass

def pontoon_list(comp):
    return [(round(float(p.get_editor_property("relative_location").x), 2), round(float(p.get_editor_property("relative_location").y), 2),
             round(float(p.get_editor_property("relative_location").z), 2), round(float(p.get_editor_property("radius")), 2))
            for p in comp.get_editor_property("buoyancy_data").get_editor_property("pontoons")]

def summary(comp):
    bd = comp.get_editor_property("buoyancy_data")
    return (pontoon_list(comp), round(float(bd.get_editor_property("buoyancy_coefficient")), 4), round(float(bd.get_editor_property("buoyancy_damp")), 2),
            round(float(bd.get_editor_property("buoyancy_damp2")), 2), bool(bd.get_editor_property("apply_drag_forces_in_water")))

def find_boat():
    boats = [a for a in eas.get_all_level_actors() if a.get_class().get_path_name() == BP_CLASS_PATH]
    if len(boats) != 1:
        raise Abort("expected one boat, found %d" % len(boats))
    return boats[0]

# ---------------------------------------------------------------- what else differs on the level boat (must be nothing)
boat = find_boat()
cdo0 = unreal.get_default_object(boat.get_class())
diff = []
for n in ["bow_axis_local", "auto_hull_size_from_pontoons", "hull_length_cm", "hull_beam_cm", "displacement_kg", "hull_linear_resistance",
          "hull_quadratic_resistance", "lateral_resistance", "main_sail_area_m2", "min_sail_angle_deg", "max_sail_angle_deg", "initial_sheet",
          "keyboard_sheet_rate", "max_yaw_rate_deg", "rudder_full_effect_speed_ms", "yaw_response", "attitude_response", "max_attitude_rate_deg",
          "attitude_inertia_scale", "level_pontoons", "wave_roll_gain", "wave_pitch_gain", "max_pitch_deg", "show_debug", "max_steering_wheel_angle",
          "auto_place_rig_components", "show_sheet_labels", "enable_heel_and_pitch", "max_speed", "boom_response", "max_boom_swing_rate_deg",
          "boom_calm_wind_ms", "mirror_main_sail_to_leeward"]:
    try:
        a, b = boat.get_editor_property(n), cdo0.get_editor_property(n)
        if str(a) != str(b):
            diff.append((n, str(a), str(b)))
    except Exception:
        pass
print("level boat settings that differ from the Blueprint:", diff if diff else "none")

# ---------------------------------------------------------------- Blueprint buoyancy
bp = eal.load_asset(BOAT_BP)
cdo = unreal.get_default_object(bp.generated_class())
bc = cdo.get_editor_property("buoyancy_component")
print("Blueprint before:", summary(bc))
bd = bc.get_editor_property("buoyancy_data")
old = list(bd.get_editor_property("pontoons"))
if not old:
    raise Abort("no pontoons to copy from")
new = []
for loc in PONTOONS:
    p = unreal.SphericalPontoon()
    p.set_editor_property("relative_location", unreal.Vector(*loc))
    p.set_editor_property("radius", RADIUS)
    new.append(p)
bd.set_editor_property("pontoons", new)
bd.set_editor_property("buoyancy_coefficient", 0.05)
bd.set_editor_property("buoyancy_damp", 1000.0)
bd.set_editor_property("buoyancy_damp2", 10.0)
bd.set_editor_property("apply_drag_forces_in_water", False)
bc.modify()
bc.set_editor_property("buoyancy_data", bd)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
bc = unreal.get_default_object(bp.generated_class()).get_editor_property("buoyancy_component")
after = summary(bc)
print("Blueprint after: ", after)
want = ([(p[0], p[1], p[2], RADIUS) for p in PONTOONS], 0.05, 1000.0, 10.0, False)
if after != want:
    raise Abort("Blueprint buoyancy did not take")
if not eal.save_loaded_asset(bp, False):
    raise Abort("could not save the Blueprint")

# ---------------------------------------------------------------- level boat
boat = find_boat()
print("level boat:", summary(boat.get_editor_property("buoyancy_component")))
if summary(boat.get_editor_property("buoyancy_component")) != want:
    if diff:
        raise Abort("the level boat has its own settings %s; not replacing it" % diff)
    loc, rot, label, folder = boat.get_actor_location(), boat.get_actor_rotation(), boat.get_actor_label(), boat.get_folder_path()
    cls = unreal.EditorAssetLibrary.load_blueprint_class(BOAT_BP)
    nb = eas.spawn_actor_from_class(cls, loc, rot)
    if not nb or not eas.destroy_actor(boat):
        raise Abort("could not replace the level boat")
    nb.set_actor_label(label)
    nb.set_folder_path(folder)
    boat = find_boat()
    print("level boat replaced by a fresh copy at", boat.get_actor_location())
if summary(boat.get_editor_property("buoyancy_component")) != want:
    raise Abort("level boat still differs")
print("level boat now:", summary(boat.get_editor_property("buoyancy_component")))

# ---------------------------------------------------------------- waves
ocean = [a for a in eas.get_all_level_actors() if a.get_class().get_name() == "WaterBodyOcean"][0]
waves = ocean.get_editor_property("water_waves")
gen = waves.get_editor_property("gerstner_wave_generator")
def hs():
    lst = waves.get_editor_property("gerstner_waves")
    return 4.0 * math.sqrt(sum(float(w.get_editor_property("amplitude")) ** 2 for w in lst) / 2.0) / 100.0
hs0 = hs()
f = TARGET_HS_M / hs0
mn0, mx0 = float(gen.get_editor_property("min_amplitude")), float(gen.get_editor_property("max_amplitude"))
print("waves before: amplitude %.1f..%.1f cm, Hs %.2f m; factor %.4f" % (mn0, mx0, hs0, f))
ocean.modify()
waves.modify()
gen.modify()
gen.set_editor_property("min_amplitude", mn0 * f)
gen.set_editor_property("max_amplitude", mx0 * f)
try:
    waves.recompute_waves(True)
except Exception as e:
    print("recompute_waves not callable (%s); relying on the edit notification" % str(e)[:60])
print("waves after: amplitude %.2f..%.2f cm, Hs %.2f m" % (float(gen.get_editor_property("min_amplitude")), float(gen.get_editor_property("max_amplitude")), hs()))
if abs(hs() - TARGET_HS_M) > 0.05:
    raise Abort("wave list did not update (Hs %.2f)" % hs())
if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level():
    raise Abort("could not save the level")
print("level saved. ALL DONE")
