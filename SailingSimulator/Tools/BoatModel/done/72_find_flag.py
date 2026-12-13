import unreal
ar = unreal.AssetRegistryHelpers.get_asset_registry()
hits = [a for a in ar.get_assets_by_path("/Game", True) if "flaga" in str(a.asset_name).lower()]
for a in hits:
    o = a.get_asset()
    extra = ""
    if isinstance(o, unreal.Texture2D):
        extra = "size %d x %d, sRGB %s, compression %s, LOD group %s, mip gen %s" % (o.blueprint_get_size_x(), o.blueprint_get_size_y(),
              o.get_editor_property("srgb"), o.get_editor_property("compression_settings"), o.get_editor_property("lod_group"), o.get_editor_property("mip_gen_settings"))
    print(str(a.package_name), str(a.asset_class_path.asset_name), extra)
bp = unreal.EditorAssetLibrary.load_asset("/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2")
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary
for h in sub.k2_gather_subobject_data_for_blueprint(bp):
    d = lib.get_data(h)
    nm = str(lib.get_variable_name(d))
    if nm in ("WindFlagPivot", "WindFlagMesh"):
        o = lib.get_object_for_blueprint(d, bp)
        print(nm, "rel", o.get_editor_property("relative_location"), "rot", o.get_editor_property("relative_rotation"), "scale", o.get_editor_property("relative_scale3d"),
              "absolute rot", o.get_editor_property("absolute_rotation"))
        if isinstance(o, unreal.StaticMeshComponent):
            print("   mesh", o.get_editor_property("static_mesh").get_path_name(), "overrides", [m.get_name() if m else None for m in o.get_editor_property("override_materials")])
