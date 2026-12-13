# Play at 5 B, then move the boat to 300 m, 3 km and 30 km from the map centre (the old floating area ended at 256 m)
# and check that it keeps floating there. Log: results/94_far_water_log.txt
import unreal, os, time, builtins
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel", "results", "94_far_water_log.txt")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
gs = unreal.GameplayStatics
f = open(OUT, "w")
SPOTS = [(30000.0, -1340.0), (300000.0, 250000.0), (3000000.0, -2000000.0)]
st = {"t0": time.time(), "phase": "wait", "next": 0.0, "spot": -1, "spot_t": 0.0, "low": {}}

def line(s):
    f.write(s + "\n"); f.flush()

def finish(msg):
    line(msg)
    for k, v in st["low"].items():
        line("RESULT %-22s lowest origin z %7.1f  lowest pontoon immersion %5.1f  highest %5.1f" % (k, v[0], v[1], v[2]))
    les.editor_request_end_play()
    line("----- stop")
    unreal.unregister_slate_post_tick_callback(builtins._far)
    f.close()

def tick(dt):
    try:
        rt = time.time() - st["t0"]
        w = ues.get_game_world()
        if not w or not gs.get_all_actors_of_class(w, unreal.SailingBoat_v2):
            return
        b = gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
        m = gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)[0]
        if st["phase"] == "wait" and rt > 10.0:
            m.start_or_resume(); m.adjust_wind_override(5.0)
            st["phase"] = "run"; st["spot_t"] = rt + 12.0; st["next"] = rt
            line("----- scenario started at 5 B")
            return
        if st["phase"] != "run":
            return
        if rt >= st["spot_t"]:
            st["spot"] += 1
            if st["spot"] >= len(SPOTS):
                finish("----- all places done")
                return
            x, y = SPOTS[st["spot"]]
            l = b.get_actor_location()
            b.set_actor_location(unreal.Vector(x, y, l.z), False, True)
            st["spot_t"] = rt + 15.0
            line("----- boat moved to x %.0f y %.0f (%.1f km from the centre)" % (x, y, (x * x + y * y) ** 0.5 / 100000.0))
            return
        if rt >= st["next"]:
            st["next"] = rt + 0.5
            l = b.get_actor_location()
            pons = b.get_editor_property("buoyancy_component").get_editor_property("buoyancy_data").get_editor_property("pontoons")
            im = [float(p.get_editor_property("immersion_depth")) for p in pons]
            wh = [float(p.get_editor_property("water_height")) for p in pons]
            key = "centre" if st["spot"] < 0 else "%.1f km" % ((SPOTS[st["spot"]][0] ** 2 + SPOTS[st["spot"]][1] ** 2) ** 0.5 / 100000.0)
            if rt > st["spot_t"] - 10.0:   # after 5 s of settling
                lo = st["low"].get(key, (1e9, 1e9, -1e9))
                st["low"][key] = (min(lo[0], l.z), min(lo[1], min(im)), max(lo[2], max(im)))
            line("%5.1f %-8s | x %9.0f y %9.0f z %8.1f | water %s | immersion %s | %4.2f kn | in water %s" % (
                rt, key, l.x, l.y, l.z, " ".join("%5.0f" % v for v in wh), " ".join("%4.0f" % v for v in im), b.get_speed_knots(),
                b.get_editor_property("buoyancy_component").is_in_water() if hasattr(b.get_editor_property("buoyancy_component"), "is_in_water") else "?"))
            if l.z < -3000:
                finish("FAILED: boat fell below -30 m at %s" % key)
    except Exception as e:
        finish("ERROR " + repr(e))

if getattr(builtins, "_far", None) is not None:
    try:
        unreal.unregister_slate_post_tick_callback(builtins._far)
    except Exception:
        pass
les.editor_request_begin_play()
builtins._far = unreal.register_slate_post_tick_callback(tick)
print("far water test started")
