# Makes the boat placed in the level use the Blueprint's buoyancy pontoons, then saves the level.
import unreal
BP_CLASS_PATH = "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2.BP_SailingBoat_v2_C"
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

def find_boat():
    boats = [a for a in eas.get_all_level_actors() if a.get_class().get_path_name() == BP_CLASS_PATH]
    assert len(boats) == 1, "expected one boat, found %d" % len(boats)
    return boats[0]

def pontoons(comp):
    return [[round(v, 2) for v in (p.relative_location.x, p.relative_location.y, p.relative_location.z)]
            for p in comp.get_editor_property("buoyancy_data").get_editor_property("pontoons")]

boat = find_boat()
cdo = unreal.get_default_object(boat.get_class())
want = pontoons(cdo.get_editor_property("buoyancy_component"))
print("blueprint pontoons:", want)
print("level boat pontoons:", pontoons(boat.get_editor_property("buoyancy_component")))

fixed = False
try:
    comp = boat.get_editor_property("buoyancy_component")
    comp.modify()
    comp.set_editor_property("buoyancy_data", cdo.get_editor_property("buoyancy_component").get_editor_property("buoyancy_data"))
    fixed = pontoons(comp) == want
    print("direct reset:", "ok" if fixed else "did not take")
except Exception as e:
    print("direct reset not allowed:", e)

if not fixed:
    # Replace the placed boat with a fresh copy of the Blueprint at the same place (it has no other settings of its own).
    loc, rot, label = boat.get_actor_location(), boat.get_actor_rotation(), boat.get_actor_label()
    folder = boat.get_folder_path()
    cls = unreal.EditorAssetLibrary.load_blueprint_class("/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2")
    new = eas.spawn_actor_from_class(cls, loc, rot)
    assert new, "could not spawn the new boat"
    assert eas.destroy_actor(boat), "could not remove the old boat"
    new.set_actor_label(label)
    new.set_folder_path(folder)
    boat = find_boat()
    print("boat replaced by a fresh copy at", boat.get_actor_location(), boat.get_actor_rotation())

now = pontoons(boat.get_editor_property("buoyancy_component"))
print("level boat pontoons now:", now)
assert now == want, "pontoons still differ"
assert boat.get_editor_property("boat_mesh").get_editor_property("static_mesh").get_name() == "SM_Hull"
assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level(), "level not saved"
print("level saved")
