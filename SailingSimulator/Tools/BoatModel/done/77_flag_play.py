# Play with 3 Beaufort: two photos of the masthead flag from the helm (control pitch 85 = view about 55 deg up, because the
# character camera is tilted 30 deg down), and the flag direction compared with the apparent wind.
import unreal, builtins, time, math
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
gs = unreal.GameplayStatics
st = {"t0": time.time(), "phase": "wait", "shots": 0, "logged": 0}
OUT = []

def tick(dt):
    try:
        rt = time.time() - st["t0"]
        w = ues.get_game_world()
        if not w or not gs.get_all_actors_of_class(w, unreal.SailingBoat_v2):
            return
        b = gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
        if st["phase"] == "wait" and rt > 10.0:
            m = gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)[0]
            m.start_or_resume()
            m.adjust_wind_override(3.0)
            st["phase"] = "run"
        if st["phase"] == "run":
            comps = {c.get_name(): c for c in b.get_components_by_class(unreal.SceneComponent)}
            if st["logged"] < 4 and rt > 18.0 + 3 * st["logged"]:
                piv = comps["WindFlagPivot"]
                r = piv.get_world_rotation()
                loc = b.get_editor_property("boat_mesh").get_world_transform().inverse_transform_location(piv.get_world_location())
                unreal.log("FLAGCHECK t %.0f pivot boat-space (%.1f, %.1f, %.1f) flag yaw %.1f pitch %.1f | boat yaw %.1f app. wind %.1f deg %.2f m/s" % (
                    rt, loc.x, loc.y, loc.z, r.yaw, r.pitch, b.get_actor_rotation().yaw, b.get_apparent_wind_angle_deg(), b.get_apparent_wind_speed_ms()))
                st["logged"] += 1
            plan = [(22.0, 0.0, 85.0, "flag_play_1"), (28.0, -15.0, 86.0, "flag_play_2")]
            if st["shots"] < len(plan) and rt > plan[st["shots"]][0]:
                _, yaw, pitch, name = plan[st["shots"]]
                gs.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=b.get_actor_rotation().yaw - 90.0 + yaw))
                unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, name + ".png")
                st["shots"] += 1
            if rt > 33.0:
                les.editor_request_end_play()
                unreal.unregister_slate_post_tick_callback(builtins._flag_play)
    except Exception as e:
        unreal.log_error("flag play: " + repr(e))
        unreal.unregister_slate_post_tick_callback(builtins._flag_play)

les.editor_request_begin_play()
builtins._flag_play = unreal.register_slate_post_tick_callback(tick)
print("started")
