# Play test: eye height of the shorter player, photo of the helm, and the barriers against the way the sphere
# moves the player (SetActorLocation with sweep, 10 cm steps, 6 m in total). Log: results/53_trace.txt
import unreal, os, time, builtins

OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel", "results", "53_trace.txt")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
gs = unreal.GameplayStatics
ML = unreal.MathLibrary
f = open(OUT, "w")
PUSHES = [("helm -> port", (0.0, 510.0, 92.0), (-1, 0, 0)),
          ("helm -> starboard", (0.0, 510.0, 92.0), (1, 0, 0)),
          ("port side deck -> port", (-170.0, 0.0, 140.0), (-1, 0, 0)),
          ("stern -> aft", (0.0, 560.0, 100.0), (0, 1, 0)),
          ("foredeck -> starboard bow", (30.0, -520.0, 170.0), (0.5, -0.87, 0))]
st = {"t0": time.time(), "phase": "wait", "i": 0, "steps": 0, "t": 0.0}

def line(s):
    f.write(s + "\n")
    f.flush()

def finish():
    les.editor_request_end_play()
    line("----- stop")
    unreal.unregister_slate_post_tick_callback(builtins._boat_trace_handle)
    f.close()

def tick(dt):
    try:
        rt = time.time() - st["t0"]
        w = ues.get_game_world()
        if not w or not gs.get_all_actors_of_class(w, unreal.SailingBoat_v2):
            return
        b = gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
        m = gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)[0]
        p = gs.get_player_pawn(w, 0)
        pc = gs.get_player_controller(w, 0)
        T = b.get_editor_property("boat_mesh").get_world_transform()
        loc = lambda v: T.inverse_transform_location(v)
        ph = st["phase"]
        if ph == "wait" and rt > 10.0:
            st["phase"] = "level"
            m.start_or_resume()
            pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=b.get_actor_rotation().yaw - 90.0))
            st["t"] = rt + 1.0
        elif ph == "level" and rt > st["t"]:
            cam = gs.get_player_camera_manager(w, 0)
            q = loc(p.get_actor_location()); e = loc(cam.get_camera_location())
            cap = p.get_component_by_class(unreal.CapsuleComponent).get_unscaled_capsule_half_height()
            line("level gaze: capsule centre z %.1f, feet z %.1f, eyes z %.1f -> eyes %.1f cm above the feet (capsule %.0f cm tall)" % (q.z, q.z - cap, e.z, e.z - (q.z - cap), 2 * cap))
            hub = loc(b.get_editor_property("steering_wheel_pivot").get_world_location())
            line("wheel hub (%.1f, %.1f, %.1f), player (%.1f, %.1f): %.0f cm between the player and the hub along the boat" % (hub.x, hub.y, hub.z, q.x, q.y, q.y - hub.y))
            pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=-20.0, yaw=b.get_actor_rotation().yaw - 90.0))
            unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, "helm_view_after.png")
            st["phase"] = "place"; st["t"] = rt + 2.0
        elif ph == "place" and rt > st["t"]:
            if st["i"] >= len(PUSHES):
                finish()
                return
            name, start, d = PUSHES[st["i"]]
            p.set_actor_location(T.transform_location(unreal.Vector(*start)), False, True)
            st["phase"] = "push"; st["steps"] = 0; st["t"] = rt + 1.0
        elif ph == "push" and rt > st["t"]:
            name, start, d = PUSHES[st["i"]]
            if st["steps"] == 0:
                q = loc(p.get_actor_location())
                line("%-26s start (%.1f, %.1f, %.1f)" % (name, q.x, q.y, q.z))
            step = ML.transform_direction(T, unreal.Vector(*d)) * 10.0
            for _ in range(3):
                p.set_actor_location(p.get_actor_location() + step, True, False)
                st["steps"] += 1
            if st["steps"] >= 60:
                q = loc(p.get_actor_location())
                cm = p.get_component_by_class(unreal.CharacterMovementComponent)
                base = cm.get_movement_base()
                line("%-26s after 6 m of sweeps: (%.1f, %.1f, %.1f) %s on %s" % (name, q.x, q.y, q.z,
                     str(cm.get_editor_property("movement_mode")).split(".")[-1].split(":")[0], base.get_name() if base else "None"))
                st["i"] += 1
                st["phase"] = "place"; st["t"] = rt + 1.0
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
print("sweep test started; log in", OUT)
