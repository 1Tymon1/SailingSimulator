# Read-only: where the water exists in the level (ocean extents, collision, water zone, landscape) and where the boat starts.
import unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = eas.get_all_level_actors()
def tryp(o, names):
    for n in names:
        try:
            print("   ", n, "=", o.get_editor_property(n))
        except Exception:
            pass
for a in actors:
    cn = a.get_class().get_name()
    if "Water" in cn or "Landscape" in cn or "Boat" in cn or "Ocean" in cn or "Manager" in cn or "Sky" in cn:
        o, e = a.get_actor_bounds(False)
        print(cn, a.get_actor_label(), "loc", a.get_actor_location(), "scale", a.get_actor_scale3d(), "bounds centre", o, "half size", e)
        tryp(a, ["zone_extent", "render_target_resolution", "local_tessellation_extent", "enable_local_only_tessellation", "water_zone_override"])
        for c in a.get_components_by_class(unreal.ActorComponent):
            ccn = c.get_class().get_name()
            if "Water" in ccn or "Ocean" in ccn or "Collision" in ccn or "Mesh" in ccn:
                print("  comp", ccn, c.get_name())
                tryp(c, ["ocean_extents", "collision_extents", "visual_extents", "saved_zone_location", "height_offset", "generate_collisions",
                         "extent", "tile_size", "extent_in_tiles", "zone_extent", "water_zone_override", "fixed_water_depth",
                         "use_fixed_water_depth", "collision_profile_name"])
                if ccn in ("OceanBoxCollisionComponent", "OceanCollisionComponent", "BoxComponent"):
                    try:
                        print("    box extent", c.get_scaled_box_extent(), "world loc", c.get_world_location())
                    except Exception:
                        pass
                try:
                    o2, e2, r2 = unreal.SystemLibrary.get_component_bounds(c)
                    print("    world bounds centre", o2, "half", e2)
                except Exception:
                    pass
