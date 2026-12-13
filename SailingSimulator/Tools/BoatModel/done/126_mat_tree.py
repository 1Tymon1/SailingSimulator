# Read-only: dump the node tree of Water_Material_VR from its output, with input pin names, to results/126_mat_tree_full.txt.
import unreal, os
mel = unreal.MaterialEditingLibrary
OUT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel", "results", "126_mat_tree_full.txt")
m = unreal.load_asset("/Game/materials/Water_Material_VR")
f = open(OUT, "w")
def desc(e):
    d = e.get_class().get_name().replace("MaterialExpression", "")
    for n in ["parameter_name", "material_function", "ignore_pause", "override_period", "period", "desc", "code", "attribute_set_types", "r", "text", "input_name"]:
        try:
            v = e.get_editor_property(n)
            if v is None or str(v) == "":
                continue
            if hasattr(v, "get_path_name"):
                v = v.get_path_name().split(".")[-1]
            d += " %s=%s" % (n, str(v).replace("\n", " ")[:150])
        except Exception:
            pass
    return d + "  [" + e.get_name() + "]"
seen = set()
def walk(e, depth, pin):
    if e is None:
        return
    first = e.get_name() not in seen
    f.write("  " * depth + ("%s: " % pin if pin else "") + desc(e) + ("" if first else "  (see above)") + "\n")
    if not first or depth > 60:
        return
    seen.add(e.get_name())
    try:
        ins = mel.get_inputs_for_material_expression(m, e)
    except Exception:
        ins = []
    try:
        names = mel.get_material_expression_input_names(e)
    except Exception:
        names = []
    for i, x in enumerate(ins):
        walk(x, depth + 1, names[i] if i < len(names) else str(i))
walk(mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_MATERIAL_ATTRIBUTES), 0, "OUTPUT")
f.close()
print("nodes:", len(seen))
