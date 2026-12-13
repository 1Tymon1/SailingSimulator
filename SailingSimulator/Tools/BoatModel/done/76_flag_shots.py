# Close-ups of the masthead flag in the editor (flag pointing along +X of the world there), then a Play session with
# 3 Beaufort of wind and two photos from the helm looking up at the masthead.
import unreal, builtins, time
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
gs = unreal.GameplayStatics
boat = [a for a in eas.get_all_level_actors() if a.get_class().get_path_name() == "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2.BP_SailingBoat_v2_C"][0]
piv = [c for c in boat.get_components_by_class(unreal.SceneComponent) if c.get_name() == "WindFlagPivot"][0].get_world_location()
centre = piv + unreal.Vector(45, 0, 0)
EDITOR = [("flag_front", centre + unreal.Vector(0, 230, 30)), ("flag_back", centre + unreal.Vector(0, -230, 30)), ("flag_masthead", centre + unreal.Vector(350, 500, -250))]
st = {"t0": time.time(), "i": 0, "next": 0.0, "phase": "editor", "shots": 0}

def tick(dt):
    try:
        now = time.time()
        if st["phase"] == "editor":
            if now < st["next"]:
                return
            if st["i"] < len(EDITOR):
                name, eye = EDITOR[st["i"]]
                tgt = piv + unreal.Vector(45, 0, -10) if name == "flag_masthead" else centre
                ues.set_level_viewport_camera_info(eye, unreal.MathLibrary.find_look_at_rotation(eye, tgt))
                les.editor_invalidate_viewports()
                unreal.SystemLibrary.execute_console_command(ues.get_editor_world(), "HighResShot 1600x900 filename=" + name)
                st["i"] += 1
                st["next"] = now + 4.0
                return
            st["phase"] = "play"
            st["t0"] = now
            les.editor_request_begin_play()
            return
        rt = now - st["t0"]
        w = ues.get_game_world()
        if not w or not gs.get_all_actors_of_class(w, unreal.SailingBoat_v2):
            return
        b = gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
        if st["phase"] == "play" and rt > 10.0:
            m = gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)[0]
            m.start_or_resume()
            m.adjust_wind_override(3.0)
            st["phase"] = "shoot"
        if st["phase"] == "shoot":
            plan = [(22.0, -5.0, 62.0, "flag_from_helm"), (27.0, 20.0, 66.0, "flag_from_helm_2")]
            if st["shots"] < len(plan) and rt > plan[st["shots"]][0]:
                _, yaw, pitch, name = plan[st["shots"]]
                gs.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=b.get_actor_rotation().yaw - 90.0 + yaw))
                unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, name + ".png")
                st["shots"] += 1
            if rt > 32.0:
                les.editor_request_end_play()
                unreal.unregister_slate_post_tick_callback(builtins._flag_shot)
    except Exception as e:
        unreal.log_error("flag shots: " + repr(e))
        unreal.unregister_slate_post_tick_callback(builtins._flag_shot)

builtins._flag_shot = unreal.register_slate_post_tick_callback(tick)
print("flag shots started")
