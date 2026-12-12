import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
gs = unreal.GameplayStatics
boat = gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
mesh = boat.get_editor_property("boat_mesh")
pivot = boat.get_editor_property("steering_wheel_pivot")
visual = boat.get_editor_property("steering_wheel_visual")
hitbox = boat.get_editor_property("steering_wheel_hitbox")
inv = mesh.get_world_transform()

def local(p):
    v = inv.inverse_transform_location(p)
    return "(%.1f, %.1f, %.1f)" % (v.x, v.y, v.z)

def wheel_state(tag):
    o, e = visual.get_local_bounds()
    c = visual.get_world_transform().transform_location((o + e) * 0.5)
    print("%s: wheel angle %.1f, pivot rot %s, wheel mesh centre in boat space %s, hitbox %s" % (
        tag, boat.get_steering_wheel_angle(), pivot.get_editor_property("relative_rotation"), local(c), local(hitbox.get_world_location())))

wheel_state("start")
boat.set_steering_wheel_angle(90.0)
wheel_state("after +90")
boat.set_steering_wheel_angle(-200.0)
wheel_state("after -200")
boat.set_steering_wheel_angle(0.0)
wheel_state("back to 0")

cam = gs.get_player_camera_manager(w, 0)
eye = cam.get_camera_location()
print("eye in boat space", local(eye))
pawn = gs.get_player_pawn(w, 0)
targets = {"wheel": hitbox, "main sheet": boat.get_editor_property("main_sheet_handle"), "jib sheet": boat.get_editor_property("jib_sheet_handle")}
for name, comp in targets.items():
    end = comp.get_world_location()
    hit = unreal.SystemLibrary.line_trace_single(w, eye, end + (end - eye) * 0.05, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [pawn],
                                                 unreal.DrawDebugTrace.NONE, True)
    if isinstance(hit, tuple):
        hit = next((h for h in hit if isinstance(h, unreal.HitResult)), None)
    hc = None
    if hit is not None:
        for item in hit.to_tuple():
            if isinstance(item, unreal.PrimitiveComponent):
                hc = item
    print("pointing at %-10s from the eyes: distance %.0f cm, first thing hit: %s" % (name, (end - eye).length(), hc.get_name() if hc else "nothing"))
for n in ("main_sheet_handle", "jib_sheet_handle", "wind_flag_pivot"):
    print(n, "in boat space", local(boat.get_editor_property(n).get_world_location()))
unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, "boat_player_view.png")
print("screenshot requested")
