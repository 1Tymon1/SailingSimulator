# The level has no reflection captures, so fully metallic surfaces reflect black. Stainless and aluminium parts get a
# light, glossy non-metallic finish instead, which reads as polished metal under the sun and the sky light.
import unreal
FOLDER = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull/"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
LOOK = {
    "Material_032": ((0.55, 0.56, 0.57), 0.25, 0.7),   # pedestal, stainless
    "Material_034": ((0.55, 0.56, 0.57), 0.25, 0.7),   # pulpits and stanchions, stainless
    "Material_036": ((0.55, 0.56, 0.57), 0.25, 0.7),   # wheel hub, stainless
    "Material_037": ((0.55, 0.56, 0.57), 0.25, 0.7),   # wheel spokes, stainless
    "Material_039": ((0.62, 0.64, 0.67), 0.35, 0.6),   # mast, boom, vang, aluminium
}
for name, (col, rough, spec) in LOOK.items():
    mi = eal.load_asset(FOLDER + name)
    mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(col[0], col[1], col[2], 1.0))
    mel.set_material_instance_scalar_parameter_value(mi, "Metallic", 0.0)
    mel.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
    mel.set_material_instance_scalar_parameter_value(mi, "Specular", spec)
    mel.update_material_instance(mi)
    if abs(mel.get_material_instance_scalar_parameter_value(mi, "Metallic")) > 1e-6:
        raise RuntimeError(name + " still metallic")
    if not eal.save_loaded_asset(mi, False):
        raise RuntimeError("could not save " + name)
    print(name, "colour", col, "roughness", rough, "specular", spec)
print("DONE")
