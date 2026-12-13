# Play session with photos from the helm after the face and material fixes: the wheel, the boom and mainsail
# (eased out to port by the wind), the mainsail and jib seen from the other side. Files in Saved/Screenshots/WindowsEditor.
import unreal, time, builtins
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
gs = unreal.GameplayStatics
# (time after start, yaw offset from the bow, pitch, file)
SHOTS = [(25.0, 0.0, -25.0, "v3_wheel"), (31.0, -45.0, 20.0, "v3_boom_sail_port"), (37.0, 35.0, 18.0, "v3_sails_starboard"),
         (43.0, -100.0, 8.0, "v3_boom_side"), (49.0, 60.0, -10.0, "v3_cockpit_starboard")]
st = {"t0": time.time(), "started": False, "done": 0}

def tick(dt):
    try:
        rt = time.time() - st["t0"]
        w = ues.get_game_world()
        if not w or not gs.get_all_actors_of_class(w, unreal.SailingBoat_v2):
            return
        b = gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
        if not st["started"] and rt > 10.0:
            st["started"] = True
            m = gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)[0]
            m.start_or_resume()
            m.adjust_wind_override(2.0)
        if st["done"] < len(SHOTS) and rt > SHOTS[st["done"]][0]:
            t, yaw, pitch, name = SHOTS[st["done"]]
            gs.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=b.get_actor_rotation().yaw - 90.0 + yaw))
            unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, name + ".png")
            st["done"] += 1
        if rt > 54.0:
            les.editor_request_end_play()
            unreal.unregister_slate_post_tick_callback(builtins._boat_trace_handle)
    except Exception as e:
        unreal.log_error("photo job: " + repr(e))
        les.editor_request_end_play()
        unreal.unregister_slate_post_tick_callback(builtins._boat_trace_handle)

if getattr(builtins, "_boat_trace_handle", None) is not None:
    try:
        unreal.unregister_slate_post_tick_callback(builtins._boat_trace_handle)
    except Exception:
        pass
les.editor_request_begin_play()
builtins._boat_trace_handle = unreal.register_slate_post_tick_callback(tick)
print("photo session started")
