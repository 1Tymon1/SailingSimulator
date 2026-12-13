# Editor viewport pictures of the whole boat from outside (no Play), from the starboard quarter.
import unreal
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
boat = [a for a in eas.get_all_level_actors() if a.get_class().get_path_name() == "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2.BP_SailingBoat_v2_C"][0]
t = boat.get_actor_transform()
eye = t.transform_location(unreal.Vector(1500, 1400, 700))
target = t.transform_location(unreal.Vector(0, 0, 500))
ues.set_level_viewport_camera_info(eye, unreal.MathLibrary.find_look_at_rotation(eye, target))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_invalidate_viewports()
unreal.SystemLibrary.execute_console_command(ues.get_editor_world(), "HighResShot 1600x900 filename=boat_outside_after")
print("requested")
