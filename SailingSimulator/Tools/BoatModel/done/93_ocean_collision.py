# The ocean's collision box (the volume the buoyancy needs to find water) was only +-256 m around the map centre,
# while the visible water reaches +-42.5 km (water zone +-2.5 km + far-distance mesh). Make the collision cover all visible water.
import unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = eas.get_all_level_actors()
ocean = [a for a in actors if a.get_class().get_name() == "WaterBodyOcean"]
assert len(ocean) == 1, "oceans: %d" % len(ocean)
ocean = ocean[0]
zone = [a for a in actors if a.get_class().get_name() == "WaterZone"][0]
mesh_half = unreal.SystemLibrary.get_component_bounds(zone.get_component_by_class(unreal.WaterMeshComponent))[1]
half_xy = round(float(mesh_half.x))
print("visible water half size:", half_xy, "cm")
assert 1000000 < half_xy < 10000000, "unexpected water mesh size"
comp = ocean.get_component_by_class(unreal.WaterBodyOceanComponent)
old = comp.get_editor_property("collision_extents")
old_z = float(old.z)
print("collision extents before:", float(old.x), float(old.y), old_z)
comp.modify()
comp.set_editor_property("collision_extents", unreal.Vector(half_xy, half_xy, old_z))
boxes = ocean.get_components_by_class(unreal.OceanBoxCollisionComponent)
for b in boxes:
    e = b.get_scaled_box_extent()
    print("collision box", b.get_name(), "half extent", float(e.x), float(e.y), float(e.z), "at", b.get_world_location())
assert len(boxes) >= 1 and all(abs(float(b.get_scaled_box_extent().x) - half_xy) < 1 for b in boxes), "collision box not rebuilt"
assert unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level(), "level not saved"
print("level saved. ALL DONE")
