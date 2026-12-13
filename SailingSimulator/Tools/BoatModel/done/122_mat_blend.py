# Read-only: blend mode of the ocean materials (decides whether a depth capture can see the water surface).
import unreal
for p in ["/Game/materials/Water_Material_VR", "/Game/materials/Water_Material_Ocean_VR", "/Water/Materials/WaterSurface/Water_FarMesh"]:
    m = unreal.load_asset(p)
    base = m
    while isinstance(base, unreal.MaterialInstance):
        base = base.get_editor_property("parent")
    print(p, "-> base", base.get_path_name(), "| blend", base.get_editor_property("blend_mode"), "| shading", base.get_editor_property("shading_model"),
          "| two sided", base.get_editor_property("two_sided"))
