# Measures the water AS RENDERED: an orthographic depth camera (only the water mesh) looks straight down at points next to the boat.
# Each sample: render, read the depth at 5 pixels, store the real-time clock and the physics floats' data. Offline the drawn
# heights are compared with the physics waves to find any time (phase) offset. Output: results/123_probe.jsonl
import unreal, os, time, builtins, json
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel", "results", "123_probe.jsonl")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
gs = unreal.GameplayStatics
rl = unreal.RenderingLibrary
f = open(OUT, "w")
CAM_Z = 3000.0
ORTHO = 1600.0
RES = 64
st = {"t0": time.time(), "phase": "wait", "next": 0.0, "n": 0}

def out(d):
    f.write(json.dumps(d) + "\n"); f.flush()

def finish(msg):
    if st.get("done"):
        return
    st["done"] = True
    try:
        unreal.unregister_slate_post_tick_callback(builtins._probe)
    except Exception:
        pass
    out({"msg": msg})
    f.close()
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
            zone = gs.get_all_actors_of_class(w, unreal.WaterZone)[0]
            rt_tex = rl.create_render_target2d(w, RES, RES, unreal.TextureRenderTargetFormat.RTF_R32F)
            cap = m.add_component_by_class(unreal.SceneCaptureComponent2D, False, unreal.Transform(), False)
            cap.set_editor_property("projection_type", unreal.CameraProjectionMode.ORTHOGRAPHIC)
            cap.set_editor_property("ortho_width", ORTHO)
            cap.set_editor_property("texture_target", rt_tex)
            cap.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_SCENE_DEPTH)
            cap.set_editor_property("capture_every_frame", False)
            cap.set_editor_property("capture_on_movement", False)
            cap.set_editor_property("primitive_render_mode", unreal.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST)
            cap.set_editor_property("show_only_actors", [zone])
            st["cap"] = cap; st["rt"] = rt_tex
            st["phase"] = "spin"; st["next"] = rt + 12.0
            out({"info": "capture ready", "zone": zone.get_name()})
            return
        if st["phase"] == "spin" and rt > st["next"]:
            st["phase"] = "rec"; st["end"] = rt + 40.0
            wl = []
            for wv in gs.get_all_actors_of_class(w, unreal.WaterBodyOcean)[0].get_editor_property("water_waves").get_editor_property("gerstner_waves"):
                d = wv.get_editor_property("direction")
                wl.append([float(wv.get_editor_property("wave_length")), float(wv.get_editor_property("amplitude")), float(wv.get_editor_property("steepness")), float(d.x), float(d.y)])
            out({"waves": wl})
            return
        if st["phase"] != "rec":
            return
        if rt > st["end"]:
            finish("ok"); return
        if rt < st["next"]:
            return
        st["next"] = rt + 0.2
        T = b.get_editor_property("boat_mesh").get_world_transform()
        # alternate between a point 6 m off the port side and the boat's own centre
        local = [(-600.0, 0.0), (0.0, 0.0), (600.0, 0.0)][st["n"] % 3]
        p = T.transform_location(unreal.Vector(local[0], local[1], 0))
        cap = st["cap"]
        cap.set_world_location_and_rotation(unreal.Vector(p.x, p.y, CAM_Z), unreal.Rotator(roll=0.0, pitch=-90.0, yaw=0.0), False, True)
        t_game = gs.get_time_seconds(w); t_real = gs.get_real_time_seconds(w)
        cap.capture_scene()
        px = {}
        for (i, j) in [(32, 32), (31, 31), (32, 31), (31, 32), (16, 32), (48, 32), (32, 16), (32, 48)]:
            c = rl.read_render_target_raw_pixel(w, st["rt"], i, j, False)
            px["%d,%d" % (i, j)] = float(c.r)
        pons = b.get_editor_property("buoyancy_component").get_editor_property("buoyancy_data").get_editor_property("pontoons")
        out({"n": st["n"], "game": t_game, "real": t_real, "x": p.x, "y": p.y, "cam_z": CAM_Z, "depth": px,
             "pon": [[p2.get_editor_property("center_location").x, p2.get_editor_property("center_location").y, float(p2.get_editor_property("water_height"))] for p2 in pons]})
        st["n"] += 1
    except Exception as e:
        finish("ERROR " + repr(e))

if getattr(builtins, "_probe", None) is not None:
    try:
        unreal.unregister_slate_post_tick_callback(builtins._probe)
    except Exception:
        pass
les.editor_request_begin_play()
builtins._probe = unreal.register_slate_post_tick_callback(tick)
print("probe started")
