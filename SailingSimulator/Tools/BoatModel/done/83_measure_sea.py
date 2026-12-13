# Play at 5 Beaufort: wave height statistics, boat motion, pontoon immersion and how much freeboard the deck keeps.
# Log: results/83_sea.txt (one line per 0.5 s plus a summary).
import unreal, os, time, builtins, math
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel", "results", "83_sea.txt")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
gs = unreal.GameplayStatics
f = open(OUT, "w")
# deck points in boat space: name -> (x, y, z)
DECK = {"bow deck": (0, -600, 80), "foredeck": (0, -450, 95), "side deck S": (190, 0, 55), "side deck P": (-190, 0, 55),
        "cockpit floor": (0, 400, 0), "stern": (0, 600, 40)}
BEAUFORT = float(os.environ.get("BOAT_TEST_B", "5"))
st = {"t0": time.time(), "phase": "wait", "next": 0.0, "samples": [], "fixed_xy": None}

def line(s):
    f.write(s + "\n"); f.flush()

def water_z(wbc, x, y, ztop):
    r = wbc.get_water_surface_info_at_location(unreal.Vector(x, y, ztop), False)
    loc = r[0] if isinstance(r, tuple) else r
    return float(loc.z)

def finish():
    S = st["samples"]
    if S:
        def stat(k):
            v = [s[k] for s in S]; m = sum(v) / len(v); sd = math.sqrt(sum((x - m) ** 2 for x in v) / len(v))
            return min(v), max(v), m, sd
        wmin, wmax, wm, wsd = stat("w_fixed")
        line("SUMMARY %.1f B: water at a fixed point: min %.0f max %.0f cm, significant wave height Hs = 4*sd = %.2f m, max crest-trough %.2f m" % (
            BEAUFORT, wmin, wmax, 4 * wsd / 100.0, (wmax - wmin) / 100.0))
        for k in ("boat_z", "heave_rel", "pitch", "heel"):
            a = stat(k); line("SUMMARY %-12s min %8.1f max %8.1f mean %8.1f sd %6.1f" % ((k,) + a))
        for n in DECK:
            a = stat("fb_" + n); line("SUMMARY freeboard %-14s min %6.0f cm  mean %6.0f cm  (negative = under water)" % ((n,) + (a[0], a[2])))
        a = stat("speed"); line("SUMMARY speed kn mean %.2f max %.2f" % (a[2], a[1]))
    les.editor_request_end_play()
    line("----- stop")
    unreal.unregister_slate_post_tick_callback(builtins._sea)
    f.close()

def tick(dt):
    try:
        rt = time.time() - st["t0"]
        w = ues.get_game_world()
        if not w or not gs.get_all_actors_of_class(w, unreal.SailingBoat_v2):
            return
        b = gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
        m = gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)[0]
        wb = gs.get_all_actors_of_class(w, unreal.WaterBodyOcean)[0]
        wbc = wb.get_component_by_class(unreal.WaterBodyComponent)
        mesh = b.get_editor_property("boat_mesh")
        T = mesh.get_world_transform()
        if st["phase"] == "wait" and rt > 10.0:
            m.start_or_resume()
            m.adjust_wind_override(BEAUFORT)
            st["phase"] = "spinup"; st["next"] = rt + 15.0
            line("----- scenario started, wind override +%.1f B" % BEAUFORT)
            return
        if st["phase"] == "spinup" and rt > st["next"]:
            l = b.get_actor_location(); st["fixed_xy"] = (l.x, l.y)
            st["phase"] = "measure"; st["end"] = rt + 40.0; st["next"] = rt
            line("----- measuring, wind now %.2f B" % m.get_beaufort())
            return
        if st["phase"] == "measure":
            if rt >= st["next"]:
                st["next"] = rt + 0.1
                c = T.transform_location(unreal.Vector(0, 0, 0))
                wc = water_z(wbc, c.x, c.y, c.z + 2000)
                s = {"w_fixed": water_z(wbc, st["fixed_xy"][0], st["fixed_xy"][1], 3000), "boat_z": c.z, "heave_rel": c.z - wc,
                     "pitch": b.get_pitch_deg(), "heel": b.get_heel_deg(), "speed": b.get_speed_knots()}
                for n, p in DECK.items():
                    q = T.transform_location(unreal.Vector(*p))
                    s["fb_" + n] = q.z - water_z(wbc, q.x, q.y, q.z + 2000)
                st["samples"].append(s)
                if len(st["samples"]) % 5 == 0:
                    bc = b.get_editor_property("buoyancy_component")
                    pons = bc.get_editor_property("buoyancy_data").get_editor_property("pontoons")
                    imm = " ".join("%4.0f" % p.get_editor_property("immersion_depth") for p in pons)
                    line("%5.1f B %.2f | boat origin z %7.1f water there %7.1f (origin - water %6.1f) | pitch %5.1f heel %5.1f | %4.2f kn | pontoon immersion %s | min freeboard %5.0f" % (
                        rt, m.get_beaufort(), c.z, wc, c.z - wc, s["pitch"], s["heel"], s["speed"], imm, min(s["fb_" + n] for n in DECK)))
            if rt > st["end"]:
                finish()
    except Exception as e:
        line("ERROR " + repr(e))
        finish()

if getattr(builtins, "_sea", None) is not None:
    try:
        unreal.unregister_slate_post_tick_callback(builtins._sea)
    except Exception:
        pass
les.editor_request_begin_play()
builtins._sea = unreal.register_slate_post_tick_callback(tick)
print("sea measurement started")
