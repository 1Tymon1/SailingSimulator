# Scripted Play session (sphere walking off for this run only): wind on, photo of the boom out to port,
# wheel hard to port until the stern passes through the wind (gybe), photo of the boom out to starboard.
# Log: results/45_trace.txt
import unreal, os, time, builtins

OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel", "results", "45_trace.txt")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
gs = unreal.GameplayStatics
st = {"t0": time.time(), "next": 0.0, "done": set()}
f = open(OUT, "w")

def line(s):
    f.write(s + "\n")
    f.flush()

def objs(w):
    return gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0], gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)[0]

def look(w, b, yaw_off, pitch, name):
    pc = gs.get_player_controller(w, 0)
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=b.get_actor_rotation().yaw - 90.0 + yaw_off))
    unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, name + ".png")
    line("----- photo " + name)

def once(key, rt, at):
    if key in st["done"] or rt < at:
        return False
    st["done"].add(key)
    return True

def tick(dt):
    try:
        rt = time.time() - st["t0"]
        if rt < st["next"]:
            return
        st["next"] = rt + 0.5
        w = ues.get_game_world()
        if not w or not gs.get_all_actors_of_class(w, unreal.SailingBoat_v2):
            line("%5.1f waiting" % rt)
            return
        b, m = objs(w)
        comps = {c.get_name(): c for c in b.get_components_by_class(unreal.SceneComponent)}
        p = gs.get_player_pawn(w, 0)
        pl = b.get_editor_property("boat_mesh").get_world_transform().inverse_transform_location(p.get_actor_location())
        line("%5.1f %.2fB | awa %6.1f | sheet %.2f | boom %6.1f pivot yaw %6.1f | sail scale x %5.2f | %4.2f kn heel %5.1f boat yaw %6.1f | pawn (%5.1f, %5.1f, %5.1f)" % (
            rt, m.get_beaufort(), b.get_apparent_wind_angle_deg(), b.get_sheet(unreal.BoatControl.MAIN_SHEET), b.get_boom_angle_deg(),
            comps["MainSailPivot"].get_editor_property("relative_rotation").yaw, comps["MainSail"].get_editor_property("relative_scale3d").x,
            b.get_speed_knots(), b.get_heel_deg(), b.get_actor_rotation().yaw, pl.x, pl.y, pl.z))
        if once("start", rt, 11.0):
            for c in gs.get_all_actors_of_class(w, unreal.BoatSphereController):
                c.set_editor_property("walk_on_deck", False)
            m.start_or_resume()
            m.adjust_wind_override(3.0)
            line("----- scenario started, +3 B, sphere walking off")
        if once("photo1", rt, 24.0):
            look(w, b, -55.0, 12.0, "sail_boom_port")
        if once("helm", rt, 27.0):
            b.set_steering_wheel_angle(-b.get_editor_property("max_steering_wheel_angle"))
            line("----- wheel hard to port")
        if "helm" in st["done"] and "centre" not in st["done"] and b.get_boom_angle_deg() > 30.0:
            st["done"].add("centre")
            b.set_steering_wheel_angle(0.0)
            st["photo_at"] = rt + 4.0
            line("----- boom over to starboard, wheel centred")
        if "photo_at" in st and once("photo2", rt, st["photo_at"]):
            look(w, b, 55.0, 12.0, "sail_boom_starboard")
        if once("stop", rt, 90.0) or ("photo2" in st["done"] and once("stop2", rt, st["photo_at"] + 3.0)):
            b.set_steering_wheel_angle(0.0)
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
print("gybe run started; log in", OUT)
