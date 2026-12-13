import unreal
bp = unreal.EditorAssetLibrary.load_asset("/Game/Movement/PlayerMovement/BP_Character")
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary
for h in sub.k2_gather_subobject_data_for_blueprint(bp):
    d = lib.get_data(h)
    o = lib.get_object_for_blueprint(d, bp)
    nm = str(lib.get_variable_name(d))
    if o is None:
        continue
    extra = ""
    if isinstance(o, unreal.SceneComponent):
        extra = "rel z %.2f" % o.get_editor_property("relative_location").z
    if isinstance(o, unreal.CapsuleComponent):
        extra += " half %.2f" % o.get_unscaled_capsule_half_height()
    print("%-20s %-40s inherited %s native %s  %s" % (nm, o.get_path_name()[-60:], lib.is_inherited_component(d), lib.is_native_component(d), extra))
cdo = unreal.get_default_object(bp.generated_class())
for c in cdo.get_components_by_class(unreal.SceneComponent):
    print("CDO comp", c.get_name(), c.get_path_name()[-70:], "rel z %.2f" % c.get_editor_property("relative_location").z,
          "parent", c.get_attach_parent().get_name() if c.get_attach_parent() else None)
print("package dirty:", unreal.EditorAssetLibrary.load_asset("/Game/Movement/PlayerMovement/BP_Character").get_outermost().is_dirty() if hasattr(bp.get_outermost(), "is_dirty") else "?")
