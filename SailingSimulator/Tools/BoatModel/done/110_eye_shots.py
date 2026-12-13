# Play at 5 B (scenario 3) and take screenshots from the player's eyes: when the drawn water at the lee deck is highest,
# and every 8 s. Each shot is logged with my predicted heights. Log: results/110_eye_shots_log.txt; images: Saved/Screenshots.
import unreal, os, time, builtins, math
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel", "results", "110_eye_shots_log.txt")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
gs = unreal.GameplayStatics
f = open(OUT, "w")
st = {"t0": time.time(), "phase": "wait", "next": 0.0, "shot_next": 0.0, "shots": 0, "fps": []}
ATT = 1.0 - math.exp(-3000.0 / 1024.0)

def line(s):
    f.write(s + "\n"); f.flush()

def wave_list(ocean):
    out = []
    for wv in ocean.get_editor_property("water_waves").get_editor_property("gerstner_waves"):
        L = float(wv.get_editor_property("wave_length")); A = float(wv.get_editor_property("amplitude")); S = float(wv.get_editor_property("steepness"))
        d = wv.get_editor_property("direction"); k = 2.0 * math.pi / L
        out.append((A, k, S / k if S > 0 else 0.0, float(d.x), float(d.y), math.sqrt(980.0 * k)))
    return out

def drawn_height(W, x, y, t):
    x0, y0 = x, y
    for _ in range(40):
        dx = dy = 0.0
        for A, k, Q, dX, dY, w in W:
            s = math.sin(k * (dX * x0 + dY * y0) - w * t)
            dx -= Q * s * dX; dy -= Q * s * dY
        x0, y0 = x - dx, y - dy
    return ATT * sum(A * math.cos(k * (dX * x0 + dY * y0) - w * t) for A, k, Q, dX, dY, w in W)

def finish(msg):
    line(msg)
    if st["fps"]:
        line("frame time: mean %.1f ms, worst %.1f ms" % (1000 * sum(st["fps"]) / len(st["fps"]), 1000 * max(st["fps"])))
    les.editor_request_end_play()
    line("----- stop")
    unreal.unregister_slate_post_tick_callback(builtins._shots)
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
            m.select_scenario(2); m.start_or_resume(); m.adjust_wind_override(5.0)
            st["phase"] = "spin"; st["next"] = rt + 15.0
            return
        if st["phase"] == "spin" and rt > st["next"]:
            st["phase"] = "run"; st["end"] = rt + 70.0; st["shot_next"] = rt + 2.0
            line("----- recording, wind %.2f B" % m.get_beaufort())
            return
        if st["phase"] != "run":
            return
        st["fps"].append(dt)
        if rt >= st["next"]:
            st["next"] = rt + 0.1
            ocean = gs.get_all_actors_of_class(w, unreal.WaterBodyOcean)[0]
            W = wave_list(ocean)
            t = gs.get_real_time_seconds(w)
            cam = gs.get_player_camera_manager(b, 0).get_camera_location()
            T = b.get_editor_property("boat_mesh").get_world_transform()
            lee = T.transform_location(unreal.Vector(-190, 0, 55))
            cock = T.transform_location(unreal.Vector(0, 400, 0))
            eye = cam.z - drawn_height(W, cam.x, cam.y, t)
            lee_c = lee.z - drawn_height(W, lee.x, lee.y, t)
            cock_c = cock.z - drawn_height(W, cock.x, cock.y, t)
            if rt >= st["shot_next"] or (lee_c < 0 and rt >= st["shot_next"] - 6.0):
                st["shots"] += 1
                st["shot_next"] = rt + 8.0
                unreal.SystemLibrary.execute_console_command(w, "HighResShot 1600x900")
                line("SHOT %d at %.1f s: eyes %.0f cm above drawn water, lee deck %.0f, cockpit floor %.0f | heel %.1f pitch %.1f | cam %s rot %s" % (
                    st["shots"], rt, eye, lee_c, cock_c, b.get_heel_deg(), b.get_pitch_deg(), cam, gs.get_player_camera_manager(b, 0).get_camera_rotation()))
        if rt > st["end"]:
            finish("----- done")
    except Exception as e:
        finish("ERROR " + repr(e))

if getattr(builtins, "_shots", None) is not None:
    try:
        unreal.unregister_slate_post_tick_callback(builtins._shots)
    except Exception:
        pass
les.editor_request_begin_play()
builtins._shots = unreal.register_slate_post_tick_callback(tick)
print("eye shots started")
