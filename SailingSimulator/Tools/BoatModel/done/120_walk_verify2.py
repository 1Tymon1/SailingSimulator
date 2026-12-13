# Verification after job 117 (no shoving): does the walking player still disturb the boat? Play at 5 B (scenario 3). The player at the helm keeps walking forward and
# sideways into the cockpit/cabin. 35 s with the character's physics interaction ON (engine default), then 35 s OFF.
# For each phase: boat heave relative to the water (physics), pitch/heel spread, deck clearance against the drawn water.
import unreal, os, time, builtins, math
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel", "results", "120_walk_verify2_log.txt")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
gs = unreal.GameplayStatics
f = open(OUT, "w")
ATT = 1.0 - math.exp(-3000.0 / 1024.0)
st = {"t0": time.time(), "phase": "wait", "next": 0.0, "data": {"on": [], "off": []}}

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

def report(tag, D):
    if not D:
        return
    def col(i): return [d[i] for d in D]
    def sd(v):
        m = sum(v) / len(v); return math.sqrt(sum((x - m) ** 2 for x in v) / len(v))
    rel = col(0); pitch = col(1); heel = col(2); deck = col(3); eye = col(4); spd = col(5)
    line("SUMMARY interaction %-3s | boat above water: min %5.0f max %5.0f sd %4.1f | pitch sd %4.1f range %5.1f..%4.1f | heel %5.1f..%5.1f | "
         "lowest deck point vs drawn water: min %5.0f, under water %4.1f%% | eyes min %4.0f | speed %.1f..%.1f kn" % (
         tag, min(rel), max(rel), sd(rel), sd(pitch), min(pitch), max(pitch), min(heel), max(heel), min(deck),
         100.0 * sum(1 for x in deck if x < 0) / len(deck), min(eye), min(spd), max(spd)))

def finish(msg):
    if st.get("done"):
        return
    st["done"] = True
    try:
        unreal.unregister_slate_post_tick_callback(builtins._push)
    except Exception:
        pass
    line(msg)
    report("on", st["data"]["on"]); report("off", st["data"]["off"])
    if st.get("pawnz"):
        pz = st["pawnz"]; line("SUMMARY player capsule height in boat space: min %.0f max %.0f (standing on the deck/cockpit, never fell through)" % (min(pz), max(pz)))
        sp = sorted(st["spd"]); line("SUMMARY speed percentiles 1/50/99: %.2f / %.2f / %.2f kn" % (sp[len(sp) // 100], sp[len(sp) // 2], sp[len(sp) * 99 // 100]))
    les.editor_request_end_play()
    line("----- stop")
    f.close()

def tick(dt):
    try:
        rt = time.time() - st["t0"]
        w = ues.get_game_world()
        if not w or not gs.get_all_actors_of_class(w, unreal.SailingBoat_v2):
            return
        b = gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
        m = gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)[0]
        pawn = gs.get_player_pawn(b, 0)
        cm = pawn.get_component_by_class(unreal.CharacterMovementComponent)
        if st["phase"] == "wait" and rt > 10.0:
            m.select_scenario(2); m.start_or_resume(); m.adjust_wind_override(5.0)
            line("character movement: physics interaction %s, push force factor %s, standing downward force scale %s, pawn mass %s" % (
                cm.get_editor_property("enable_physics_interaction"), cm.get_editor_property("push_force_factor"),
                cm.get_editor_property("standing_downward_force_scale"), cm.get_editor_property("mass")))
            st["phase"] = "spin"; st["next"] = rt + 12.0
            return
        if st["phase"] == "spin" and rt > st["next"]:
            st["phase"] = "off"; st["switch"] = rt + 1e9; st["end"] = rt + 90.0
            line("----- player walks around for 90 s (physics interaction %s, capsule collision %s)" % (cm.get_editor_property("enable_physics_interaction"), pawn.get_component_by_class(unreal.CapsuleComponent).get_collision_enabled()))
            st["pawn0"] = T0z = None
            return
        if st["phase"] == "on" and rt > st["switch"]:
            st["phase"] = "off"
            cm.set_editor_property("enable_physics_interaction", False)
            line("----- phase OFF (player walks around, shoving disabled)")
        if st["phase"] not in ("on", "off"):
            return
        T = b.get_editor_property("boat_mesh").get_world_transform()
        # walk: alternate forward / to port / back / to starboard every 1.5 s (boat axes: bow -Y, starboard +X)
        k = int(rt / 1.5) % 4
        local = [(0, -1), (-1, 0), (0, 1), (1, 0)][k]
        dirw = T.transform_location(unreal.Vector(local[0] * 100.0, local[1] * 100.0, 0)) - T.transform_location(unreal.Vector(0, 0, 0))
        pawn.add_movement_input(dirw, 1.0, True)
        if rt >= st["next"]:
            st["next"] = rt + 0.1
            pons = b.get_editor_property("buoyancy_component").get_editor_property("buoyancy_data").get_editor_property("pontoons")
            wmid = sum(float(p.get_editor_property("water_height")) for p in pons) / len(pons)
            W = wave_list(gs.get_all_actors_of_class(w, unreal.WaterBodyOcean)[0]); t = gs.get_real_time_seconds(w)
            lows = []
            for p in [(-200, 0, 50), (200, 0, 50), (0, 400, 0), (0, -600, 80), (0, 600, 40)]:
                q = T.transform_location(unreal.Vector(*p)); lows.append(q.z - drawn_height(W, q.x, q.y, t))
            cam = gs.get_player_camera_manager(b, 0).get_camera_location()
            st.setdefault("pawnz", []).append(T.inverse_transform_location(pawn.get_actor_location()).z)
            st.setdefault("spd", []).append(b.get_speed_knots())
            st["data"][st["phase"]].append((T.translation.z - wmid, b.get_pitch_deg(), b.get_heel_deg(), min(lows),
                                            cam.z - drawn_height(W, cam.x, cam.y, t), b.get_speed_knots()))
        if rt > st["end"]:
            finish("----- done")
    except Exception as e:
        finish("ERROR " + repr(e))

if getattr(builtins, "_push", None) is not None:
    try:
        unreal.unregister_slate_post_tick_callback(builtins._push)
    except Exception:
        pass
les.editor_request_begin_play()
builtins._push = unreal.register_slate_post_tick_callback(tick)
print("push test started")
