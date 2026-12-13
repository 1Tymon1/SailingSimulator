# After the material fix: Play at 5 B, two screenshots 1.5 s apart from the helm, to see that the waves render and move.
import unreal, os, time, builtins
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel", "results", "129_render_check_log.txt")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
gs = unreal.GameplayStatics
f = open(OUT, "w")
st = {"t0": time.time(), "phase": "wait", "shots": 0}
def finish(msg):
    if st.get("done"):
        return
    st["done"] = True
    try:
        unreal.unregister_slate_post_tick_callback(builtins._rc)
    except Exception:
        pass
    f.write(msg + "\n"); f.close()
    les.editor_request_end_play()
def tick(dt):
    try:
        rt = time.time() - st["t0"]
        w = ues.get_game_world()
        if not w or not gs.get_all_actors_of_class(w, unreal.SailingBoat_v2):
            return
        b = gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
        m = gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)[0]
        if st["phase"] == "wait" and rt > 8.0:
            m.select_scenario(2); m.start_or_resume(); m.adjust_wind_override(5.0)
            st["phase"] = "run"; st["next"] = rt + 12.0
            return
        if st["phase"] == "run" and rt > st["next"]:
            T = b.get_editor_property("boat_mesh").get_world_transform()
            look = T.transform_location(unreal.Vector(-100.0, 0, 0)) - T.transform_location(unreal.Vector(0, 0, 0))
            import math
            gs.get_player_controller(b, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=-10.0, yaw=math.degrees(math.atan2(look.y, look.x))))
            unreal.SystemLibrary.execute_console_command(w, "HighResShot 1600x900")
            st["shots"] += 1
            f.write("shot %d at %.1f s, heel %.1f\n" % (st["shots"], rt, b.get_heel_deg())); f.flush()
            st["next"] = rt + 1.5
            if st["shots"] >= 2:
                st["phase"] = "end"; st["end"] = rt + 2.0
            return
        if st["phase"] == "end" and rt > st["end"]:
            finish("done")
    except Exception as e:
        finish("ERROR " + repr(e))
if getattr(builtins, "_rc", None) is not None:
    try:
        unreal.unregister_slate_post_tick_callback(builtins._rc)
    except Exception:
        pass
les.editor_request_begin_play()
builtins._rc = unreal.register_slate_post_tick_callback(tick)
print("render check started")
