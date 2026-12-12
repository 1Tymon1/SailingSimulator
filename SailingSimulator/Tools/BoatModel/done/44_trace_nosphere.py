# Scripted Play session: logs the player and the boat every 0.5 s (real time) to results/44_trace.txt.
#  0 s  start Play          12 s  start the scenario (normal wind ramp)
# 13 s  +3 Beaufort         45 s  stop Play   (sphere walking off for this run)
import unreal, os, time, builtins

OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel", "results", "44_trace.txt")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
gs = unreal.GameplayStatics
st = {"t0": time.time(), "next": 0.0, "started": False, "boosted": False, "stopped": False}
f = open(OUT, "w")

def line(s):
    f.write(s + "\n")
    f.flush()

def sample(rt):
    w = ues.get_game_world()
    if not w:
        line("%5.1f no game world" % rt)
        return None
    bs = gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)
    ms = gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)
    p = gs.get_player_pawn(w, 0)
    if not bs or not ms or not p:
        line("%5.1f world not ready" % rt)
        return w
    b, m = bs[0], ms[0]
    t = b.get_editor_property("boat_mesh").get_world_transform()
    pl = t.inverse_transform_location(p.get_actor_location())
    cm = p.get_component_by_class(unreal.CharacterMovementComponent)
    base = cm.get_movement_base() if cm else None
    v = p.get_velocity()
    bv = b.get_editor_property("boat_mesh").get_physics_linear_velocity()
    line("%5.1f %-8s %.2fB | pawn (%7.1f, %7.1f, %8.1f) v(%5.0f,%5.0f,%5.0f) %-8s base %-9s | boat z %6.1f v(%4.0f,%4.0f,%4.0f) heel %5.1f pitch %5.1f boom %6.1f %4.2fkn awa %6.1f" % (
        rt, str(m.get_state()).split(".")[-1].split(":")[0], m.get_beaufort(), pl.x, pl.y, pl.z, v.x, v.y, v.z,
        str(cm.get_editor_property("movement_mode")).split(".")[-1].split(":")[0] if cm else "?",
        base.get_name() if base else "None", b.get_actor_location().z, bv.x, bv.y, bv.z,
        b.get_heel_deg(), b.get_pitch_deg(), b.get_boom_angle_deg(), b.get_speed_knots(), b.get_apparent_wind_angle_deg()))
    return w

def tick(dt):
    try:
        rt = time.time() - st["t0"]
        if rt < st["next"]:
            return
        st["next"] = rt + 0.5
        w = sample(rt)
        if w and not st["started"] and rt >= 11.0:
            m = gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)[0]
            m.start_or_resume()
            st["started"] = True
            sph = gs.get_all_actors_of_class(w, unreal.BoatSphereController)
            for c in sph:
                c.set_editor_property("walk_on_deck", False)
            line("----- sphere controllers: %d, walking on deck switched off for this run" % len(sph))
            line("----- scenario started")
        if w and not st["boosted"] and rt >= 13.0:
            m = gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)[0]
            m.adjust_wind_override(3.0)
            st["boosted"] = True
            line("----- +3 Beaufort")
        if rt >= 45.0 and not st["stopped"]:
            st["stopped"] = True
            les.editor_request_end_play()
            line("----- stop")
            unreal.unregister_slate_post_tick_callback(builtins._boat_trace_handle)
            f.close()
    except Exception as e:
        line("ERROR " + repr(e))
        unreal.unregister_slate_post_tick_callback(builtins._boat_trace_handle)
        f.close()

if getattr(builtins, "_boat_trace_handle", None) is not None:
    try:
        unreal.unregister_slate_post_tick_callback(builtins._boat_trace_handle)
    except Exception:
        pass
les.editor_request_begin_play()
builtins._boat_trace_handle = unreal.register_slate_post_tick_callback(tick)
print("trace started; output in", OUT)
