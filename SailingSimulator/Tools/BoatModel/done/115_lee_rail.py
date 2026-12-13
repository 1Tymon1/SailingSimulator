# Play, scenario 2 at 5.0 B for 60.0 s: how high the player's eyes and the deck are above the water AS DRAWN.
# The drawn surface is rebuilt from the live wave list the same way the water shader does it (all waves shift the mesh
# sideways together), and compared with the physics water the floats use. Log: results/115_lee_rail_log.txt
import unreal, os, time, builtins, math
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel", "results", "115_lee_rail_log.txt")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
gs = unreal.GameplayStatics
f = open(OUT, "w")
BEAUFORT, SCN, DUR = 5.0, 2, 60.0
DECK = {"bow deck": (0, -600, 80), "side deck P": (-190, 0, 55), "side deck S": (190, 0, 55), "cockpit floor": (0, 400, 0), "stern": (0, 600, 40)}
st = {"t0": time.time(), "phase": "wait", "next": 0.0, "eye": [], "deck": {n: [] for n in DECK}, "phys_diff": [], "drawn_vs_phys": [], "n": 0}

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
    # the mesh vertex (x0, y0) is drawn at (x0 + dx, y0 + dy): find the vertex that lands on (x, y)
    x0, y0 = x, y
    for _ in range(40):
        dx = dy = 0.0
        for A, k, Q, dX, dY, w in W:
            s = math.sin(k * (dX * x0 + dY * y0) - w * t)
            dx -= Q * s * dX; dy -= Q * s * dY
        x0, y0 = x - dx, y - dy
    return sum(A * math.cos(k * (dX * x0 + dY * y0) - w * t) for A, k, Q, dX, dY, w in W)

def physics_height(W, x, y, t):
    # same per-wave approximation as UGerstnerWaterWaves::GetWaveHeightAtPosition
    h = 0.0
    for A, k, Q, dX, dY, w in W:
        p = k * (dX * x + dY * y) - w * t
        o1, z1 = -Q * math.sin(p), A * math.cos(p)
        if Q == 0:
            h += z1; continue
        m = math.fmod(p, 2 * math.pi)
        if m < 0: m += 2 * math.pi
        g = Q if m < math.pi else -Q
        p2 = p + k * g
        o2, z2 = -Q * math.sin(p2) + g, A * math.cos(p2)
        if o1 > o2: o1, o2, z1, z2 = o2, o1, z2, z1
        den = o2 - o1
        h += z1 + (z2 - z1) * ((0 - o1) / (den if den > 0 else 1.0))
    return h

ATT = 1.0 - math.exp(-3000.0 / (2048.0 / 2.0))   # depth attenuation (no ground: 30 m fallback depth on both sides)

def water_time(w, b):
    # calibrated in job 106: the water clock equals the world's real time (matches the floats to 0.6 cm)
    return gs.get_real_time_seconds(w)

def pct(v, q):
    v = sorted(v); return v[min(len(v) - 1, int(q * len(v)))]

def finish(msg):
    if st.get("finished"):
        return
    st["finished"] = True
    try:
        unreal.unregister_slate_post_tick_callback(builtins._eye)
    except Exception:
        pass
    line(msg)
    if st["eye"]:
        e = st["eye"]
        line("SUMMARY eyes above drawn water: min %.0f cm, 1%% lowest %.0f cm, mean %.0f cm  (%d samples)" % (min(e), pct(e, 0.01), sum(e) / len(e), len(e)))
        for n, v in st["deck"].items():
            wet = 100.0 * sum(1 for x in v if x < 0) / len(v)
            line("SUMMARY %-14s above drawn water: min %5.0f cm  mean %5.0f cm  under water %4.1f%% of the time" % (n, min(v), sum(v) / len(v), wet))
        d = st["phys_diff"]; line("SUMMARY check: my physics-water formula vs the floats' water height: mean |diff| %.1f cm, max %.1f cm" % (sum(abs(x) for x in d) / len(d), max(abs(x) for x in d)))
        dts = st.get("dts", [1])
        line("SUMMARY frame time mean %.1f ms (%.0f fps), worst %.1f ms" % (1000 * sum(dts) / len(dts), len(dts) / sum(dts), 1000 * max(dts)))
        d = st["drawn_vs_phys"]; line("SUMMARY drawn minus physics water at the eyes: mean |diff| %.1f cm, max %.1f cm" % (sum(abs(x) for x in d) / len(d), max(abs(x) for x in d)))
    try:
        unreal.SystemLibrary.execute_console_command(ues.get_game_world(), "t.MaxFPS 0")
    except Exception:
        pass
    les.editor_request_end_play()
    line("----- stop")
    unreal.unregister_slate_post_tick_callback(builtins._eye)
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
            m.select_scenario(SCN); m.start_or_resume(); m.adjust_wind_override(BEAUFORT)
            unreal.SystemLibrary.execute_console_command(w, "t.MaxFPS 0")
            st["phase"] = "spinup"; st["next"] = rt + 15.0
            line("----- scenario %d (max heel %.0f) started, wind override +%.1f B" % (m.get_scenario_index(), m.get_max_heel_deg(), BEAUFORT))
            return
        if st["phase"] == "spinup" and rt > st["next"]:
            pawn = gs.get_player_pawn(b, 0)
            T0 = b.get_editor_property("boat_mesh").get_world_transform()
            spot = T0.transform_location(unreal.Vector(-150, 0, 150))
            pawn.set_actor_location(spot, False, True)
            st["phase"] = "measure"; st["end"] = rt + DUR; st["next"] = rt; st["shot"] = rt + 3.0
            line("----- player moved to boat-space (-150, 0), now at %s" % T0.inverse_transform_location(pawn.get_actor_location()))
            line("----- measuring, wind %.2f B" % m.get_beaufort())
            return
        if st["phase"] != "measure":
            return
        st.setdefault("dts", []).append(dt)
        if rt >= st["next"]:
            st["next"] = rt + 0.1
            ocean = gs.get_all_actors_of_class(w, unreal.WaterBodyOcean)[0]
            W = wave_list(ocean)
            t = water_time(w, b)
            cam = gs.get_player_camera_manager(b, 0).get_camera_location()
            T = b.get_editor_property("boat_mesh").get_world_transform()
            # check the physics formula against the floats
            for p in b.get_editor_property("buoyancy_component").get_editor_property("buoyancy_data").get_editor_property("pontoons"):
                c = p.get_editor_property("center_location")
                st["phys_diff"].append(float(p.get_editor_property("water_height")) - ATT * physics_height(W, c.x, c.y, t))
            dw = ATT * drawn_height(W, cam.x, cam.y, t)
            st["drawn_vs_phys"].append(dw - ATT * physics_height(W, cam.x, cam.y, t))
            st["eye"].append(cam.z - dw)
            pc = gs.get_player_controller(b, 0)
            look = T.transform_location(unreal.Vector(-1 * 100.0, 0 * 100.0, 0)) - T.transform_location(unreal.Vector(0, 0, 0))
            pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=-15.0, yaw=math.degrees(math.atan2(look.y, look.x))))
            if rt >= st["shot"]:
                st["shot"] = rt + 6.0
                unreal.SystemLibrary.execute_console_command(w, "HighResShot 1600x900")
                line("SHOT at %.1f s: eyes %.0f cm above drawn water, heel %.1f, player at boat-space %s" % (rt, cam.z - dw, b.get_heel_deg(), T.inverse_transform_location(gs.get_player_pawn(b, 0).get_actor_location())))
            for n, p in DECK.items():
                q = T.transform_location(unreal.Vector(*p))
                st["deck"][n].append(q.z - ATT * drawn_height(W, q.x, q.y, t))
            st["n"] += 1
            if st["n"] % 20 == 0:
                line("%5.1f B %.2f | eyes %6.0f above drawn water | cockpit floor %5.0f | lee side %5.0f | heel %5.1f pitch %5.1f | pawn-to-boat %s" % (
                    rt, m.get_beaufort(), st["eye"][-1], st["deck"]["cockpit floor"][-1], min(st["deck"]["side deck P"][-1], st["deck"]["side deck S"][-1]),
                    b.get_heel_deg(), b.get_pitch_deg(), T.inverse_transform_location(cam)))
        if rt > st["end"]:
            finish("----- done")
    except Exception as e:
        finish("ERROR " + repr(e))

if getattr(builtins, "_eye", None) is not None:
    try:
        unreal.unregister_slate_post_tick_callback(builtins._eye)
    except Exception:
        pass
les.editor_request_begin_play()
builtins._eye = unreal.register_slate_post_tick_callback(tick)
print("eye test started")
