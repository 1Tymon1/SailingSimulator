# Preview only (nothing is saved): turns the boom of the boat in the level 40 deg to starboard and takes a picture from above the stern.
import unreal
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
boat = [a for a in eas.get_all_level_actors() if a.get_class().get_path_name() == "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2.BP_SailingBoat_v2_C"][0]
comps = {c.get_name(): c for c in boat.get_components_by_class(unreal.SceneComponent)}
pivot = comps["MainSailPivot"]
print("pivot rel before", pivot.get_editor_property("relative_rotation"))
# yaw -40 turns the aft-pointing boom (+Y) towards +X = starboard
pivot.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=-40.0), False, False)
print("pivot rel now", pivot.get_editor_property("relative_rotation"))
end = comps["MainSailBoom"].get_world_transform().transform_location(unreal.Vector(0, 620, 0))
print("boom end in boat space", boat.get_editor_property("boat_mesh").get_world_transform().inverse_transform_location(end))
t = boat.get_actor_transform()
eye = t.transform_location(unreal.Vector(300, 2200, 1400))
target = t.transform_location(unreal.Vector(0, 100, 400))
ues.set_level_viewport_camera_info(eye, unreal.MathLibrary.find_look_at_rotation(eye, target))
unreal.SystemLibrary.execute_console_command(ues.get_editor_world(), "HighResShot 1600x900 filename=sail_preview_starboard")
print("shot requested")
