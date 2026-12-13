# Read-only: what drives the World Position Offset (vertex movement) of the ocean's VR water material, compared with the engine's ocean material.
import unreal
mel = unreal.MaterialEditingLibrary
def walk(mat, node, depth, seen, out):
    if node is None or depth > 25:
        return
    key = node.get_path_name()
    if key in seen:
        return
    seen.add(key)
    desc = node.get_class().get_name()
    for n in ["parameter_name", "material_function", "constant", "r", "texture", "desc", "input_name", "function_name"]:
        try:
            v = node.get_editor_property(n)
            if v is not None and str(v) != "":
                desc += " %s=%s" % (n, v.get_path_name() if hasattr(v, "get_path_name") else v)
        except Exception:
            pass
    out.append("  " * depth + desc)
    try:
        for i in mel.get_inputs_for_material_expression(mat, node):
            walk(mat, i, depth + 1, seen, out)
    except Exception as e:
        out.append("  " * depth + "  (inputs ? %s)" % str(e)[:60])
for path in ["/Game/materials/Water_Material_VR", "/Water/Materials/WaterSurface/Water_Material"]:
    m = unreal.load_asset(path)
    print("=====", path, m)
    if not m:
        continue
    for prop in [unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET]:
        out = []
        walk(m, mel.get_material_property_input_node(m, prop), 0, set(), out)
        print("WPO graph (%d nodes):" % len(out))
        print("\n".join(out[:150]))
    try:
        print("usage/tessellation:", m.get_editor_property("material_domain"), m.get_editor_property("shading_model"))
    except Exception:
        pass
