import unreal
mel = unreal.MaterialEditingLibrary
m = unreal.load_asset("/InterchangeAssets/Materials/PBRSurfaceMaterial_MR")
print(m.get_path_name(), m.get_class().get_name(), "two sided", m.get_editor_property("two_sided"), "blend", m.get_editor_property("blend_mode"))
for fn in ("get_vector_parameter_names", "get_scalar_parameter_names", "get_texture_parameter_names", "get_static_switch_parameter_names"):
    print(fn, [str(x) for x in getattr(mel, fn)(m)])
for pn in [str(x) for x in mel.get_scalar_parameter_names(m)]:
    print("  scalar default", pn, mel.get_material_default_scalar_parameter_value(m, pn))
for pn in [str(x) for x in mel.get_vector_parameter_names(m)]:
    print("  vector default", pn, mel.get_material_default_vector_parameter_value(m, pn))
for pn in [str(x) for x in mel.get_static_switch_parameter_names(m)]:
    print("  switch default", pn, mel.get_material_default_static_switch_parameter_value(m, pn))
