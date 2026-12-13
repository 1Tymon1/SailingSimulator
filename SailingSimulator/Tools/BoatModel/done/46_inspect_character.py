# Read-only: the player character Blueprint (components, capsule, camera), the player controller defaults,
# the level PlayerStart and the steering wheel components of the boat.
import unreal
ar = unreal.AssetRegistryHelpers.get_asset_registry()
found = [a for a in ar.get_all_assets() if str(a.asset_name) == "BP_Character"]
print("BP_Character assets:", [str(a.package_name) for a in found])
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary

def dump_bp(path):
    bp = unreal.EditorAssetLibrary.load_asset(path)
    print("==", path, "parent", bp.generated_class().get_super_class().get_name() if hasattr(bp.generated_class(), "get_super_class") else "?")
    for h in sub.k2_gather_subobject_data_for_blueprint(bp):
        d = lib.get_data(h)
        o = lib.get_object_for_blueprint(d, bp)
        if o is None:
            continue
        name = str(lib.get_variable_name(d))
        par = o.get_attach_parent().get_name() if isinstance(o, unreal.SceneComponent) and o.get_attach_parent() else "-"
        extra = ""
        if isinstance(o, unreal.SceneComponent):
            extra = "rel loc %s rot %s scale %s" % (o.get_editor_property("relative_location"), o.get_editor_property("relative_rotation"), o.get_editor_property("relative_scale3d"))
        if isinstance(o, unreal.CapsuleComponent):
            extra += " | capsule half-height %.1f radius %.1f" % (o.get_unscaled_capsule_half_height(), o.get_unscaled_capsule_radius())
        if isinstance(o, unreal.CameraComponent):
            extra += " | use pawn control rotation %s, lock to hmd %s" % (o.get_editor_property("use_pawn_control_rotation"), o.get_editor_property("lock_to_hmd"))
        if isinstance(o, unreal.CharacterMovementComponent):
            extra += " | max step %.1f walk speed %.1f jump z %.1f walkable %.1f can jump? crouched half %.1f" % (
                o.get_editor_property("max_step_height"), o.get_editor_property("max_walk_speed"), o.get_editor_property("jump_z_velocity"),
                o.get_walkable_floor_angle(), o.get_editor_property("crouched_half_height"))
        print("  %-28s %-28s parent %-20s %s" % (name, o.get_class().get_name(), par, extra))
    cdo = unreal.get_default_object(bp.generated_class())
    for p in ("base_eye_height", "crouched_eye_height"):
        try:
            print("  cdo", p, cdo.get_editor_property(p))
        except Exception as e:
            print("  cdo", p, "?")

for a in found:
    dump_bp(str(a.package_name))

pc = unreal.get_default_object(unreal.BoatPlayerController)
for p in ("pointer_reach_cm", "grab_reach_cm", "sheet_pull_length_cm", "mouse_sheet_sensitivity"):
    try:
        print("controller", p, pc.get_editor_property(p))
    except Exception:
        pass
print("controller props with reach:", [n for n in dir(pc) if "reach" in n.lower() or "distance" in n.lower()])

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in eas.get_all_level_actors():
    if isinstance(a, unreal.PlayerStart):
        print("PlayerStart", a.get_actor_location(), a.get_actor_rotation())
    if a.get_class().get_name() == "BP_SailingBoat_v2_C":
        t = a.get_editor_property("boat_mesh").get_world_transform()
        print("boat", a.get_actor_location(), a.get_actor_rotation())
        for c in a.get_components_by_class(unreal.SceneComponent):
            if "Steering" in c.get_name() or c.get_name() in ("MainSheetHandle",):
                print("  %s rel %s parent %s" % (c.get_name(), c.get_editor_property("relative_location"), c.get_attach_parent().get_name()))
