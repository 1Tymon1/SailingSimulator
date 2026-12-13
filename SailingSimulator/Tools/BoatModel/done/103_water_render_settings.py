# Read-only: ocean settings that change how high the drawn waves are compared with the physics waves.
import unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = eas.get_all_level_actors()
ocean = [a for a in actors if a.get_class().get_name() == "WaterBodyOcean"][0]
c = ocean.get_component_by_class(unreal.WaterBodyOceanComponent)
for n in ["target_wave_mask_depth", "max_wave_height_offset", "fixed_water_depth", "use_fixed_water_depth", "water_material", "water_hlod_material",
          "underwater_post_process_material", "water_static_mesh_material", "water_info_material", "affects_landscape", "shape_dilation",
          "water_zone_override", "height_offset", "always_generate_water_mesh_tiles", "water_mesh_override"]:
    try:
        print("ocean", n, "=", c.get_editor_property(n))
    except Exception as e:
        print("ocean", n, "?", str(e)[:70])
mat = c.get_editor_property("water_material")
def dump_mat(m, tag):
    if m is None:
        return
    print(tag, m.get_path_name(), m.get_class().get_name())
    mel = unreal.MaterialEditingLibrary
    try:
        for p in mel.get_scalar_parameter_names(m):
            print("   scalar", p, mel.get_material_instance_scalar_parameter_value(m, p) if isinstance(m, unreal.MaterialInstance) else mel.get_material_default_scalar_parameter_value(m, p))
    except Exception as e:
        print("   scalar list ?", str(e)[:80])
    if isinstance(m, unreal.MaterialInstance):
        dump_mat(m.get_editor_property("parent"), tag + " parent")
dump_mat(mat, "water material")
zone = [a for a in actors if a.get_class().get_name() == "WaterZone"][0]
wm = zone.get_component_by_class(unreal.WaterMeshComponent)
for n in ["far_distance_material", "far_distance_mesh_extent", "tile_size", "extent_in_tiles", "lod_scale", "tessellation_factor"]:
    try:
        print("watermesh", n, "=", wm.get_editor_property(n))
    except Exception as e:
        print("watermesh", n, "?", str(e)[:70])
for n in ["capture_z_offset", "half_precision_texture"]:
    try:
        print("zone", n, "=", zone.get_editor_property(n))
    except Exception as e:
        print("zone", n, "?", str(e)[:70])
# anything else that could be ground under the water
for a in actors:
    cn = a.get_class().get_name()
    if "Landscape" in cn or "WaterBodyExclusion" in cn or "Island" in cn or "Custom" in cn:
        print("other water/ground actor:", cn, a.get_actor_label(), a.get_actor_location())
