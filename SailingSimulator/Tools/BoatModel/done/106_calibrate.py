# Records raw data to calibrate the wave clock: wave list, every clock the game offers, float positions and their water heights.
# Output: results/106_calibrate.jsonl (one line per sample), 20 s at 5 B in scenario 3.
import unreal, os, time, builtins, json
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel", "results", "106_calibrate.jsonl")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
gs = unreal.GameplayStatics
f = open(OUT, "w")
st = {"t0": time.time(), "phase": "wait", "next": 0.0, "n": 0}

def done(msg):
    f.write(json.dumps({"msg": msg}) + "\n"); f.close()
    les.editor_request_end_play()
    unreal.unregister_slate_post_tick_callback(builtins._cal)

def tick(dt):
    try:
        rt = time.time() - st["t0"]
        w = ues.get_game_world()
        if not w or not gs.get_all_actors_of_class(w, unreal.SailingBoat_v2):
            return
        b = gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
        m = gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)[0]
        if st["phase"] == "wait" and rt > 10.0:
            m.select_scenario(2); m.start_or_resume(); m.adjust_wind_override(5.0)
            st["phase"] = "spin"; st["next"] = rt + 12.0
            return
        if st["phase"] == "spin" and rt > st["next"]:
            st["phase"] = "rec"; st["end"] = rt + 20.0
            ocean = gs.get_all_actors_of_class(w, unreal.WaterBodyOcean)[0]
            wl = []
            for wv in ocean.get_editor_property("water_waves").get_editor_property("gerstner_waves"):
                d = wv.get_editor_property("direction")
                wl.append([float(wv.get_editor_property("wave_length")), float(wv.get_editor_property("amplitude")), float(wv.get_editor_property("steepness")), float(d.x), float(d.y)])
            pon = b.get_editor_property("buoyancy_component").get_editor_property("buoyancy_data").get_editor_property("pontoons")[0]
            names = [n for n in dir(pon) if not n.startswith("_")]
            f.write(json.dumps({"waves": wl, "pontoon_fields": names}) + "\n")
            return
        if st["phase"] != "rec":
            return
        if rt > st["end"]:
            done("ok"); return
        rec = {"game": gs.get_time_seconds(w), "real": gs.get_real_time_seconds(w), "unpaused": gs.get_unpaused_time_seconds(w),
               "audio": gs.get_audio_time_seconds(w), "acc": gs.get_accurate_real_time()[0] if isinstance(gs.get_accurate_real_time(), tuple) else 0}
        ps = []
        for p in b.get_editor_property("buoyancy_component").get_editor_property("buoyancy_data").get_editor_property("pontoons"):
            e = {}
            for n in ["center_location", "relative_location", "water_height", "immersion_depth", "water_plane_location", "water_surface_position", "socket_rotation", "offset"]:
                try:
                    v = p.get_editor_property(n)
                    e[n] = [float(v.x), float(v.y), float(v.z)] if hasattr(v, "x") else (float(v) if isinstance(v, (int, float)) else str(v))
                except Exception:
                    pass
            ps.append(e)
        rec["p"] = ps
        f.write(json.dumps(rec) + "\n")
    except Exception as e:
        done("ERROR " + repr(e))

if getattr(builtins, "_cal", None) is not None:
    try:
        unreal.unregister_slate_post_tick_callback(builtins._cal)
    except Exception:
        pass
les.editor_request_begin_play()
builtins._cal = unreal.register_slate_post_tick_callback(tick)
print("calibration started")
