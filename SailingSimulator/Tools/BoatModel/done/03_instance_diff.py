# Read-only: which properties of the boat placed in the level differ from the Blueprint defaults.
import unreal, json, os
BP_CLASS = "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2.BP_SailingBoat_v2_C"
out = {"actor": {}, "components": {}, "level_refs": []}
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
boat = [a for a in actors if a.get_class().get_path_name() == BP_CLASS][0]
cdo = unreal.get_default_object(boat.get_class())

def props(cls):
    names = []
    for p in dir(cls):
        if not p.startswith("_"):
            names.append(p)
    return names

NA = object()

def safe(o, n):
    try:
        return o.get_editor_property(n)
    except Exception:
        return NA

def same(a, b):
    try:
        return a == b
    except Exception:
        return str(a) == str(b)

# Actor-level properties declared on SailingBoat_v2
for n in ["bow_axis_local","auto_hull_size_from_pontoons","hull_length_cm","hull_beam_cm","displacement_kg","hull_linear_resistance",
          "hull_quadratic_resistance","lateral_resistance","main_sail_area_m2","jib_area_m2","min_sail_angle_deg","max_sail_angle_deg",
          "initial_sheet","keyboard_sheet_rate","max_yaw_rate_deg","rudder_full_effect_speed_ms","yaw_response","attitude_response",
          "max_attitude_rate_deg","attitude_inertia_scale","level_pontoons","wave_roll_gain","wave_pitch_gain","max_pitch_deg",
          "show_debug","max_steering_wheel_angle","auto_place_rig_components","show_sheet_labels","enable_heel_and_pitch","max_speed",
          "max_forward_force","max_turn_torque","tags"]:
    a, b = safe(boat, n), safe(cdo, n)
    if a is NA or b is NA:
        continue
    if not same(a, b):
        out["actor"][n] = [str(a), str(b)]

arch = {c.get_name(): c for c in cdo.get_components_by_class(unreal.ActorComponent)} if hasattr(cdo, "get_components_by_class") else {}
for c in boat.get_components_by_class(unreal.ActorComponent):
    d = {}
    for n in ["relative_location","relative_rotation","relative_scale3d","static_mesh","override_materials","visible","hidden_in_game",
              "body_instance","buoyancy_data","box_extent","cast_shadow","mobility","can_character_step_up_on","component_tags"]:
        v = safe(c, n)
        if v is NA:
            continue
        d[n] = str(v)[:400]
    out["components"][c.get_name()] = d
out["cdo_component_names"] = list(arch.keys())
out["boat_label"] = boat.get_actor_label()
out["boat_folder"] = str(boat.get_folder_path())
# anything in the level that points at the boat actor
for a in actors:
    if a == boat:
        continue
    for n in props(a.__class__):
        pass
print(json.dumps(out, indent=1, default=str))
