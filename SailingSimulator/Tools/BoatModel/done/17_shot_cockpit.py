import unreal
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
boat = [a for a in eas.get_all_level_actors() if a.get_class().get_path_name() == "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2.BP_SailingBoat_v2_C"][0]
t = boat.get_actor_transform()
eye = t.transform_location(unreal.Vector(0,1000,450))
target = t.transform_location(unreal.Vector(0,380,60))
ues.set_level_viewport_camera_info(eye, unreal.MathLibrary.find_look_at_rotation(eye, target))
unreal.SystemLibrary.execute_console_command(ues.get_editor_world(), "HighResShot 1600x900 filename=boat_cockpit")
print("shot requested: boat_cockpit")
