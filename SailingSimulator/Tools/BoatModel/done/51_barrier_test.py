# Scripted Play test of the deck barriers, the shorter player and the moved wheel. Log: results/51_trace.txt
# The player is put next to each part of the deck edge and walks outwards for 3 s; then, back at the helm,
# 3 Beaufort of wind with the sphere walking left ON (the case that threw the player overboard before).
import unreal, os, time, builtins

OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel", "results", "51_trace.txt")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
gs = unreal.GameplayStatics
ML = unreal.MathLibrary
f = open(OUT, "w")

# name, start (boat space), walk direction (boat space)
TESTS = [("port side deck", (-175.0, 0.0, 140.0), (-1, 0, 0)),
         ("starboard side deck", (175.0, 0.0, 140.0), (1, 0, 0)),
         ("stern", (0.0, 560.0, 100.0), (0, 1, 0)),
         ("stern quarter", (110.0, 560.0, 110.0), (0.7, 0.7, 0)),
         ("foredeck to bow", (0.0, -540.0, 170.0), (0, -1, 0)),
         ("foredeck to port", (-40.0, -500.0, 170.0), (-1, 0, 0))]
st = {"t0": time.time(), "next": 0.0, "phase": "start", "test": 0, "t_phase": 0.0, "minx": 1e9, "maxx": -1e9, "miny": 1e9, "maxy": -1e9, "minz": 1e9}

def line(s):
    f.write(s + "\n")
    f.flush()

def world():
    w = ues.get_game_world()
    if not w or not gs.get_all_actors_of_class(w, unreal.SailingBoat_v2):
        return None, None, None, None
    return w, gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0], gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)[0], gs.get_player_pawn(w, 0)

def local(b, p):
    return b.get_editor_property("boat_mesh").get_world_transform().inverse_transform_location(p)

def state(b, p):
    q = local(b, p.get_actor_location())
    cm = p.get_component_by_class(unreal.CharacterMovementComponent)
    base = cm.get_movement_base()
    return q, "%s on %s" % (str(cm.get_editor_property("movement_mode")).split(".")[-1].split(":")[0], base.get_name() if base else "None")

def finish():
    les.editor_request_end_play()
    line("----- stop")
    unreal.unregister_slate_post_tick_callback(builtins._boat_trace_handle)
    f.close()

def tick(dt):
    try:
        rt = time.time() - st["t0"]
        w, b, m, p = world()
        if w is None:
            return
        T = b.get_editor_property("boat_mesh").get_world_transform()
        ph = st["phase"]
        if ph == "start" and rt > 10.0:
            m.start_or_resume()
            cap = p.get_component_by_class(unreal.CapsuleComponent)
            cam = gs.get_player_camera_manager(w, 0)
            q, s = state(b, p)
            e = local(b, cam.get_camera_location())
            line("player: capsule half height %.1f, at (%.1f, %.1f, %.1f) %s, eye at (%.1f, %.1f, %.1f) in boat space" % (
                cap.get_unscaled_capsule_half_height(), q.x, q.y, q.z, s, e.x, e.y, e.z))
            hb = b.get_editor_property("steering_wheel_hitbox")
            end = hb.get_world_location()
            eye = cam.get_camera_location()
            hit = unreal.SystemLibrary.line_trace_single(w, eye, end + (end - eye) * 0.1, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [p], unreal.DrawDebugTrace.NONE, True)
            hc = None
            if hit is not None:
                for item in (hit.to_tuple() if hasattr(hit, "to_tuple") else ()):
                    if isinstance(item, unreal.PrimitiveComponent):
                        hc = item
            wl = local(b, end)
            line("wheel hub at (%.1f, %.1f, %.1f); from the eyes %.0f cm; first thing the pointer hits: %s" % (wl.x, wl.y, wl.z, (end - eye).length(), hc.get_name() if hc else "nothing"))
            pc = gs.get_player_controller(w, 0)
            pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=-18.0, yaw=b.get_actor_rotation().yaw - 90.0))
            unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, "helm_view_after.png")
            st["phase"] = "teleport"; st["t_phase"] = rt + 2.0
            return
        if ph == "teleport" and rt > st["t_phase"]:
            if st["test"] >= len(TESTS):
                p.set_actor_location(T.transform_location(unreal.Vector(0.0, 510.0, 95.0)), False, True)
                st["phase"] = "gust"; st["t_phase"] = rt + 2.0
                return
            name, start, d = TESTS[st["test"]]
            p.set_actor_location(T.transform_location(unreal.Vector(*start)), False, True)
            st["phase"] = "settle"; st["t_phase"] = rt + 1.0
            return
        if ph == "settle" and rt > st["t_phase"]:
            q, s = state(b, p)
            line("%-20s start (%.1f, %.1f, %.1f) %s" % (TESTS[st["test"]][0], q.x, q.y, q.z, s))
            st["phase"] = "walk"; st["t_phase"] = rt + 3.0
            return
        if ph == "walk":
            name, start, d = TESTS[st["test"]]
            p.add_movement_input(ML.transform_direction(T, unreal.Vector(*d)), 1.0, False)
            if rt > st["t_phase"]:
                q, s = state(b, p)
                line("%-20s after 3 s walking outwards: (%.1f, %.1f, %.1f) %s" % (name, q.x, q.y, q.z, s))
                st["test"] += 1
                st["phase"] = "teleport"; st["t_phase"] = rt
            return
        if ph == "gust" and rt > st["t_phase"]:
            q, s = state(b, p)
            sph = gs.get_all_actors_of_class(w, unreal.BoatSphereController)
            line("----- back at the helm (%.1f, %.1f, %.1f) %s; +3 Beaufort, sphere walking on deck: %s" % (
                q.x, q.y, q.z, s, [c.get_editor_property("walk_on_deck") for c in sph]))
            m.adjust_wind_override(3.0)
            st["phase"] = "gustlog"; st["t_phase"] = rt + 30.0; st["next"] = rt
            return
        if ph == "gustlog":
            if rt >= st["next"]:
                st["next"] = rt + 1.0
                q, s = state(b, p)
                st["minx"] = min(st["minx"], q.x); st["maxx"] = max(st["maxx"], q.x)
                st["miny"] = min(st["miny"], q.y); st["maxy"] = max(st["maxy"], q.y); st["minz"] = min(st["minz"], q.z)
                line("%5.1f player (%7.1f, %6.1f, %6.1f) %s | heel %5.1f boom %6.1f" % (rt, q.x, q.y, q.z, s, b.get_heel_deg(), b.get_boom_angle_deg()))
            if rt > st["t_phase"]:
                line("gust: player x %.1f..%.1f, y %.1f..%.1f, lowest z %.1f (boat space)" % (st["minx"], st["maxx"], st["miny"], st["maxy"], st["minz"]))
                finish()
    except Exception as e:
        line("ERROR " + repr(e))
        finish()

if getattr(builtins, "_boat_trace_handle", None) is not None:
    try:
        unreal.unregister_slate_post_tick_callback(builtins._boat_trace_handle)
    except Exception:
        pass
les.editor_request_begin_play()
builtins._boat_trace_handle = unreal.register_slate_post_tick_callback(tick)
print("barrier test started; log in", OUT)
