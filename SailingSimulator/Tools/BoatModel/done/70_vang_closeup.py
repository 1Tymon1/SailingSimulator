# Editor viewport close-ups of the vang from starboard and from port (no Play).
import unreal, builtins, time
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
boat = [a for a in eas.get_all_level_actors() if a.get_class().get_path_name() == "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2.BP_SailingBoat_v2_C"][0]
t = boat.get_actor_transform()
VIEWS = [("vang_starboard", unreal.Vector(260, -60, 260)), ("vang_port", unreal.Vector(-260, -60, 260))]
st = {"i": 0, "next": 0.0}

def shoot(dt):
    now = time.time()
    if now < st["next"]:
        return
    if st["i"] >= len(VIEWS):
        unreal.unregister_slate_post_tick_callback(builtins._vang_shot)
        return
    name, eye_l = VIEWS[st["i"]]
    eye = t.transform_location(eye_l)
    target = t.transform_location(unreal.Vector(0, -110, 190))
    ues.set_level_viewport_camera_info(eye, unreal.MathLibrary.find_look_at_rotation(eye, target))
    les.editor_invalidate_viewports()
    unreal.SystemLibrary.execute_console_command(ues.get_editor_world(), "HighResShot 1600x900 filename=" + name)
    st["i"] += 1
    st["next"] = now + 4.0

builtins._vang_shot = unreal.register_slate_post_tick_callback(shoot)
print("close-ups requested")
