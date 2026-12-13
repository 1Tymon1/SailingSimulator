# Play at 4 Beaufort with the 3 m (full size) waves: boat motion, pontoon immersion, deck freeboard.
# Water height comes from the pontoons (water_height includes the waves). Log: results/101_sea4_scn2_sea.txt
import unreal, os, time, builtins, math
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel", "results", "101_sea4_scn2_sea.txt")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
gs = unreal.GameplayStatics
f = open(OUT, "w")
BEAUFORT = 4
# deck points (boat space) and the pontoon whose water height is used for them
DECK = {"bow deck": ((0, -600, 80), 0), "foredeck": ((0, -450, 95), 0), "side deck P": ((-190, 0, 55), 2),
        "side deck S": ((190, 0, 55), 3), "cockpit floor": ((0, 400, 0), 1), "stern": ((0, 600, 40), 1)}
st = {"t0": time.time(), "phase": "wait", "next": 0.0, "samples": [], "last_z": None, "crossings": [], "prev_dev": None}

def line(s):
    f.write(s + "\n"); f.flush()

def finish():
    S = st["samples"]
    if S:
        def stat(k):
            v = [s[k] for s in S]; m = sum(v) / len(v); sd = math.sqrt(sum((x - m) ** 2 for x in v) / len(v))
            return min(v), max(v), m, sd
        a = stat("wmid"); line("SUMMARY %.1f B water under the boat (mean of pontoons): min %.0f max %.0f, 4*sd = %.2f m" % (BEAUFORT, a[0], a[1], 4 * a[3] / 100.0))
        for k in ("boat_z", "heave_rel", "pitch", "heel", "imm_min", "imm_max", "speed"):
            a = stat(k); line("SUMMARY %-10s min %8.1f max %8.1f mean %8.1f sd %6.1f" % ((k,) + a))
        for n in DECK:
            a = stat("fb_" + n); line("SUMMARY freeboard %-14s min %6.0f cm  mean %6.0f cm  (negative = under water)" % (n, a[0], a[2]))
        c = st["crossings"]
        if len(c) > 2:
            line("SUMMARY heave: mean period between upward crossings %.2f s (%d crossings)" % ((c[-1] - c[0]) / (len(c) - 1), len(c)))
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
        mesh = b.get_editor_property("boat_mesh")
        T = mesh.get_world_transform()
        if st["phase"] == "wait" and rt > 10.0:
            m.select_scenario(1)
            m.start_or_resume()
            m.adjust_wind_override(BEAUFORT)
            st["phase"] = "spinup"; st["next"] = rt + 15.0
            line("----- scenario %d started (max heel %.0f), wind override +%.1f B" % (m.get_scenario_index(), m.get_max_heel_deg(), BEAUFORT))
            return
        if st["phase"] == "spinup" and rt > st["next"]:
            st["phase"] = "measure"; st["end"] = rt + 40.0; st["next"] = rt
            line("----- measuring, wind now %.2f B" % m.get_beaufort())
            return
        if st["phase"] == "measure":
            if rt >= st["next"]:
                st["next"] = rt + 0.1
                pons = b.get_editor_property("buoyancy_component").get_editor_property("buoyancy_data").get_editor_property("pontoons")
                wh = [float(p.get_editor_property("water_height")) for p in pons]
                im = [float(p.get_editor_property("immersion_depth")) for p in pons]
                c = T.transform_location(unreal.Vector(0, 0, 0))
                wmid = sum(wh) / len(wh)
                s = {"wmid": wmid, "boat_z": c.z, "heave_rel": c.z - wmid, "pitch": b.get_pitch_deg(), "heel": b.get_heel_deg(),
                     "speed": b.get_speed_knots(), "imm_min": min(im), "imm_max": max(im)}
                for n, (p, k) in DECK.items():
                    s["fb_" + n] = T.transform_location(unreal.Vector(*p)).z - wh[k]
                S = st["samples"]; S.append(s)
                mean_z = sum(x["boat_z"] for x in S) / len(S)
                dev = c.z - mean_z
                if st["prev_dev"] is not None and st["prev_dev"] < 0 <= dev and len(S) > 20:
                    st["crossings"].append(rt)
                st["prev_dev"] = dev
                if len(S) % 5 == 0:
                    line("%5.1f B %.2f | origin z %7.1f water %7.1f (rel %6.1f) | pitch %5.1f heel %5.1f | %5.2f kn | immersion %s | min freeboard %5.0f" % (
                        rt, m.get_beaufort(), c.z, wmid, c.z - wmid, s["pitch"], s["heel"], s["speed"], " ".join("%4.0f" % x for x in im),
                        min(s["fb_" + n] for n in DECK)))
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
