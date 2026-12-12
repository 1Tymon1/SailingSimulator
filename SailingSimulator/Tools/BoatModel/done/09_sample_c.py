import unreal, time
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
w = ues.get_game_world()
print("time", time.strftime("%H:%M:%S"), "game world:", w.get_name() if w else None)
if w:
    gs = unreal.GameplayStatics
    print("game time %.2f paused %s" % (gs.get_time_seconds(w), gs.is_game_paused(w)))
    for b in gs.get_all_actors_of_class(w, unreal.SailingBoat_v2):
        m = b.get_editor_property("boat_mesh")
        l = m.get_world_location(); r = m.get_world_rotation()
        print("boat %s loc (%.1f, %.1f, %.1f) rot p%.2f y%.2f r%.2f heel %.2f pitch %.2f speed %.2f kn vel %s" % (b.get_name(), l.x, l.y, l.z, r.pitch, r.yaw, r.roll,
              b.get_heel_deg(), b.get_pitch_deg(), b.get_speed_knots(), m.get_physics_linear_velocity()))
        print("  mass %.1f kg, waterline (origin-100) z = %.1f" % (m.get_mass(), l.z - 100.0))
        bc = b.get_editor_property("buoyancy_component")
        for i, p in enumerate(bc.get_editor_property("buoyancy_data").get_editor_property("pontoons")):
            print("  pontoon %d centre z %.1f water %.1f immersion %.1f in_water %s" % (i, p.center_location.z, p.water_height, p.immersion_depth, p.is_in_water))
        wh = b.get_editor_property("steering_wheel_hitbox")
        print("  wheel hitbox world", wh.get_world_location() if wh else None)
    pawn = gs.get_player_pawn(w, 0)
    if pawn:
        pl = pawn.get_actor_location()
        print("pawn %s loc (%.1f, %.1f, %.1f)" % (pawn.get_name(), pl.x, pl.y, pl.z))
        cm = pawn.get_editor_property("character_movement") if hasattr(pawn, "get_movement_base") else None
        if cm:
            base = pawn.get_movement_base()
            print("  movement mode %s on ground %s base %s" % (cm.get_editor_property("movement_mode"), cm.is_moving_on_ground(), base.get_owner().get_name() + "." + base.get_name() if base else None))
            for b in gs.get_all_actors_of_class(w, unreal.SailingBoat_v2):
                rel = b.get_editor_property("boat_mesh").get_component_transform().inverse_transform_location(pl)
                print("  pawn in boat space (%.1f, %.1f, %.1f)  (capsule bottom at %.1f, cockpit floor at 5)" % (rel.x, rel.y, rel.z, rel.z - 88))
