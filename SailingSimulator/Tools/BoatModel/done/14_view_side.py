import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
gs = unreal.GameplayStatics
boat = gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
pc = gs.get_player_controller(w, 0)
t = boat.get_editor_property("boat_mesh").get_world_transform()

def shot(name, eye_local, target_local):
    eye = t.transform_location(eye_local)
    target = t.transform_location(target_local)
    rot = unreal.MathLibrary.find_look_at_rotation(eye, target)
    cams = [c for c in gs.get_all_actors_of_class(w, unreal.CameraActor) if c.get_actor_label().startswith("BoatModelCheckCam") or c.get_name().startswith("BoatModelCheckCam")]
    cam = cams[0] if cams else gs.begin_deferred_actor_spawn_from_class(w, unreal.CameraActor, unreal.Transform(eye, rot, unreal.Vector(1, 1, 1)))
    if not cams:
        gs.finish_spawning_actor(cam, unreal.Transform(eye, rot, unreal.Vector(1, 1, 1)))
    cam.set_actor_location_and_rotation(eye, rot, False, True)
    pc.set_view_target_with_blend(cam, 0.0)
    unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, name)
    print("shot", name)

shot("boat_side.png", unreal.Vector(2400, 0, 350), unreal.Vector(0, 0, 150))
