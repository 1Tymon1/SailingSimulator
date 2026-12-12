import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
gs = unreal.GameplayStatics
b = gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
t = b.get_editor_property("boat_mesh").get_world_transform()
cam = gs.get_player_camera_manager(w, 0)
e = t.inverse_transform_location(cam.get_camera_location())
print("camera in boat space (%.1f, %.1f, %.1f) rot %s fov %.1f" % (e.x, e.y, e.z, cam.get_camera_rotation(), cam.get_fov_angle()))
p = gs.get_player_pawn(w, 0)
pl = t.inverse_transform_location(p.get_actor_location())
print("pawn %s in boat space (%.1f, %.1f, %.1f)" % (p.get_name(), pl.x, pl.y, pl.z))
print("boat loc", b.get_actor_location(), "rot", b.get_actor_rotation())
fwd = cam.get_camera_rotation().get_forward_vector()
s = cam.get_camera_location()
hit = unreal.SystemLibrary.line_trace_single(w, s, s + fwd * 5000.0, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [p], unreal.DrawDebugTrace.NONE, True)
print("trace along view:", hit)
for c in b.get_components_by_class(unreal.SceneComponent):
    if c.get_name() in ("MainSailPivot", "MainSail", "MainSailBoom", "Mast"):
        print(c.get_name(), "visible", c.is_visible(), "world", c.get_world_location())
