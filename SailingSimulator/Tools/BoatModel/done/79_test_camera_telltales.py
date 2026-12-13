import unreal, builtins, time
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
gs = unreal.GameplayStatics
st = {"t0": time.time(), "phase": "wait", "k": 0, "next": 0.0}
PITCHES = [-60.0, -20.0, 0.0, 30.0, 60.0, 85.0]
SHOTS = [(70.0, -12.0, "telltales_starboard"), (-70.0, -12.0, "telltales_port"), (0.0, 75.0, "flag_desktop_lookup")]

def log(s):
    unreal.log("CAMTEST " + s)

def tick(dt):
    try:
        now = time.time(); rt = now - st["t0"]
        w = ues.get_game_world()
        if not w or not gs.get_all_actors_of_class(w, unreal.SailingBoat_v2):
            return
        b = gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
        pc = gs.get_player_controller(w, 0)
        cam = gs.get_player_camera_manager(w, 0)
        T = b.get_editor_property("boat_mesh").get_world_transform()
        yaw0 = b.get_actor_rotation().yaw - 90.0
        ph = st["phase"]
        if ph == "wait" and rt > 10.0:
            m = gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)[0]
            m.start_or_resume(); m.adjust_wind_override(3.0)
            st["phase"] = "pitch"; st["next"] = rt + 1.0
            return
        if ph == "pitch" and rt > st["next"]:
            if st["k"] > 0:
                p = PITCHES[st["k"] - 1]
                e = T.inverse_transform_location(cam.get_camera_location())
                r = cam.get_camera_rotation()
                log("control pitch %5.1f -> view pitch %5.1f yaw diff %5.1f | eye in boat space (%.1f, %.1f, %.1f)" % (p, r.pitch, r.yaw - yaw0, e.x, e.y, e.z))
            if st["k"] < len(PITCHES):
                pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=PITCHES[st["k"]], yaw=yaw0))
                st["k"] += 1; st["next"] = rt + 0.7
                return
            st["phase"] = "tell"; st["next"] = rt + 1.0
            return
        if ph == "tell" and rt > st["next"]:
            comps = {c.get_name(): c for c in b.get_components_by_class(unreal.SceneComponent)}
            f = comps["WindFlagPivot"].get_world_rotation()
            for n in ("Telltale_S1", "Telltale_S2", "Telltale_S3", "Telltale_P1", "Telltale_P2", "Telltale_P3"):
                r = comps[n].get_world_rotation()
                l = T.inverse_transform_location(comps[n].get_world_location())
                log("%s at (%.1f, %.1f, %.1f): yaw %.1f pitch %.1f | flag yaw %.1f pitch %.1f" % (n, l.x, l.y, l.z, r.yaw, r.pitch, f.yaw, f.pitch))
            log("apparent wind %.1f deg %.2f m/s" % (b.get_apparent_wind_angle_deg(), b.get_apparent_wind_speed_ms()))
            st["phase"] = "shots"; st["k"] = 0; st["next"] = rt
            return
        if ph == "shots" and rt > st["next"]:
            if st["k"] < len(SHOTS):
                yo, p, name = SHOTS[st["k"]]
                pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=p, yaw=yaw0 + yo))
                unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, name + ".png")
                st["k"] += 1; st["next"] = rt + 5.0
                return
            les.editor_request_end_play()
            unreal.unregister_slate_post_tick_callback(builtins._camtest)
    except Exception as e:
        unreal.log_error("camtest: " + repr(e))
        les.editor_request_end_play()
        unreal.unregister_slate_post_tick_callback(builtins._camtest)

les.editor_request_begin_play()
builtins._camtest = unreal.register_slate_post_tick_callback(tick)
print("started")
