# Puts the boom of the boat in the level back on the centre line (undoes the preview of job 23) and saves the level,
# so that closing the editor cannot store the preview angle.
import unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
boat = [a for a in eas.get_all_level_actors() if a.get_class().get_path_name() == "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2.BP_SailingBoat_v2_C"][0]
comps = {c.get_name(): c for c in boat.get_components_by_class(unreal.SceneComponent)}
pivot = comps["MainSailPivot"]
pivot.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False, False)
r = pivot.get_editor_property("relative_rotation")
print("pivot rel", r)
if abs(r.yaw) > 1e-3 or abs(r.pitch) > 1e-3 or abs(r.roll) > 1e-3:
    raise RuntimeError("not restored")
loc = boat.get_editor_property("boat_mesh").get_world_transform().inverse_transform_location(pivot.get_world_location())
print("pivot location in boat space", loc)
if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level():
    raise RuntimeError("could not save the level")
print("level saved")
