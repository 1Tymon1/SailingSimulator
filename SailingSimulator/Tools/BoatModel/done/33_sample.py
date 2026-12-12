# Prints the state of the wind, the main sheet, the boom and the mainsail in the running game.
import unreal, time
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
w = ues.get_game_world()
gs = unreal.GameplayStatics
if not w:
    print("no game world")
else:
    mgr = gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)
    if mgr:
        m = mgr[0]
        print("t %.1f state %s wind %.2f B = %.2f m/s from yaw %.0f" % (gs.get_time_seconds(w), m.get_state(), m.get_beaufort(), m.get_wind_speed_ms(), m.get_wind_from_yaw_deg()))
    for b in gs.get_all_actors_of_class(w, unreal.SailingBoat_v2):
        comps = {c.get_name(): c for c in b.get_components_by_class(unreal.SceneComponent)}
        sheet = b.get_sheet(unreal.BoatControl.MAIN_SHEET)
        limit = 85.0 + (8.0 - 85.0) * sheet
        piv = comps.get("MainSailPivot"); sail = comps.get("MainSail"); boom = comps.get("MainSailBoom")
        hull = b.get_editor_property("boat_mesh").get_world_transform()
        end = hull.inverse_transform_location(boom.get_world_transform().transform_location(unreal.Vector(0, 620, 0))) if boom else None
        import math
        geo = math.degrees(math.atan2(end.x, end.y + 189.256)) if end else float("nan")
        print("  app wind %.2f m/s at %.1f deg | sheet %.2f (limit %.1f) | boom %.1f deg (pivot yaw %.1f, boom end at %.1f deg to starboard) | sail scale %s | speed %.2f kn heel %.1f yaw %.1f" % (
            b.get_apparent_wind_speed_ms(), b.get_apparent_wind_angle_deg(), sheet, limit, b.get_boom_angle_deg(),
            piv.get_editor_property("relative_rotation").yaw if piv else float("nan"), geo,
            ("(%.2f, %.2f, %.2f)" % tuple(getattr(sail.get_editor_property("relative_scale3d"), a) for a in "xyz")) if sail else None,
            b.get_speed_knots(), b.get_heel_deg(), b.get_actor_rotation().yaw))
        print("  status:", b.get_status_text() if hasattr(b, "get_status_text") else "-")
