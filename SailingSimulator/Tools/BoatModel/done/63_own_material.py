# Creates M_BoatSurface (BaseColor / Metallic / Roughness / Specular parameters, nothing else, so ambient occlusion
# stays at its neutral default) and moves Material_026..040 onto it with the same values as job 57.
import unreal
FOLDER = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary

path = FOLDER + "/M_BoatSurface"
if eal.does_asset_exist(path):
    raise RuntimeError("M_BoatSurface already exists")
mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_BoatSurface", FOLDER, unreal.Material, unreal.MaterialFactoryNew())
if not mat:
    raise RuntimeError("could not create the material")

def vec(name, x, y, default):
    e = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", default)
    return e

def scal(name, x, y, default):
    e = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", default)
    return e

bc = vec("BaseColor", -400, -200, unreal.LinearColor(0.7, 0.7, 0.7, 1.0))
me = scal("Metallic", -400, 0, 0.0)
sp = scal("Specular", -400, 100, 0.5)
ro = scal("Roughness", -400, 200, 0.5)
ok = [mel.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR),
      mel.connect_material_property(me, "", unreal.MaterialProperty.MP_METALLIC),
      mel.connect_material_property(sp, "", unreal.MaterialProperty.MP_SPECULAR),
      mel.connect_material_property(ro, "", unreal.MaterialProperty.MP_ROUGHNESS)]
print("connections:", ok)
if not all(ok):
    raise RuntimeError("could not connect the parameters")
mel.recompile_material(mat)
if not eal.save_loaded_asset(mat, False):
    raise RuntimeError("could not save M_BoatSurface")
print("M_BoatSurface created; parameters:", [str(x) for x in mel.get_vector_parameter_names(mat)] + [str(x) for x in mel.get_scalar_parameter_names(mat)])

STAINLESS = ((0.78, 0.78, 0.78), 1.0, 0.22, 0.5)
LOOK = {
    "Material_026": ((0.70, 0.71, 0.70), 0.0, 0.30, 0.5, False),
    "Material_027": ((0.30, 0.15, 0.06), 0.0, 0.65, 0.4, False),
    "Material_028": ((0.015, 0.018, 0.022), 0.0, 0.08, 0.5, False),
    "Material_029": ((0.025, 0.025, 0.030), 0.0, 0.70, 0.4, False),
    "Material_030": ((0.60, 0.60, 0.60), 0.0, 0.40, 0.5, False),
    "Material_031": ((0.03, 0.03, 0.035), 0.0, 0.40, 0.5, False),
    "Material_032": STAINLESS + (False,),
    "Material_033": ((0.03, 0.03, 0.03), 0.0, 0.50, 0.5, False),
    "Material_034": STAINLESS + (False,),
    "Material_035": ((0.72, 0.70, 0.64), 0.0, 0.85, 0.3, True),
    "Material_036": STAINLESS + (False,),
    "Material_037": STAINLESS + (False,),
    "Material_038": ((0.02, 0.018, 0.015), 0.0, 0.60, 0.4, False),
    "Material_039": ((0.85, 0.86, 0.88), 1.0, 0.35, 0.5, False),
    "Material_040": ((0.72, 0.70, 0.64), 0.0, 0.85, 0.3, True),
}
for name, (col, metal, rough, spec, two) in LOOK.items():
    mi = eal.load_asset(FOLDER + "/" + name)
    mel.clear_all_material_instance_parameters(mi)
    mel.set_material_instance_parent(mi, mat)
    mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(col[0], col[1], col[2], 1.0))
    mel.set_material_instance_scalar_parameter_value(mi, "Metallic", metal)
    mel.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
    mel.set_material_instance_scalar_parameter_value(mi, "Specular", spec)
    bpo = mi.get_editor_property("base_property_overrides")
    bpo.set_editor_property("override_two_sided", two)
    bpo.set_editor_property("two_sided", two)
    mi.set_editor_property("base_property_overrides", bpo)
    mel.update_material_instance(mi)
    c = mel.get_material_instance_vector_parameter_value(mi, "BaseColor")
    if mi.get_editor_property("parent") != mat or abs(c.g - col[1]) > 1e-4 or mi.get_editor_property("base_property_overrides").get_editor_property("two_sided") != two:
        raise RuntimeError(name + ": settings did not stick")
    if not eal.save_loaded_asset(mi, False):
        raise RuntimeError("could not save " + name)
print("15 materials now use M_BoatSurface. DONE")
