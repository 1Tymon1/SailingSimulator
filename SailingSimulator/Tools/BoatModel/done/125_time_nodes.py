# Read-only: find Time nodes and wave/time-related function calls in Water_Material_VR and show what consumes them (up to the outputs).
import unreal
mel = unreal.MaterialEditingLibrary
m = unreal.load_asset("/Game/materials/Water_Material_VR")
exprs = None
for getter in (lambda: m.get_editor_property("editor_only_data").get_editor_property("expression_collection").get_editor_property("expressions"),
               lambda: m.get_editor_property("expressions")):
    try:
        exprs = list(getter())
        break
    except Exception as e:
        print("getter failed:", str(e)[:100])
print("expressions:", len(exprs) if exprs else None)

def desc(e):
    d = e.get_class().get_name().replace("MaterialExpression", "")
    for n in ["parameter_name", "material_function", "ignore_pause", "override_period", "period", "desc", "code", "output_type", "r", "text"]:
        try:
            v = e.get_editor_property(n)
            if v is None or str(v) == "":
                continue
            if hasattr(v, "get_path_name"):
                v = v.get_path_name().split(".")[-1]
            s = str(v).replace("\n", " ")
            d += " %s=%s" % (n, s[:120])
        except Exception:
            pass
    return d

consumers = {}
for e in exprs or []:
    try:
        ins = mel.get_inputs_for_material_expression(m, e)
    except Exception:
        ins = []
    for i in ins:
        if i is not None:
            consumers.setdefault(i.get_name(), []).append(e)

def chain(e, depth, seen):
    if depth > 12 or e.get_name() in seen:
        return
    seen.add(e.get_name())
    print("  " * depth + "-> " + desc(e))
    for c in consumers.get(e.get_name(), []):
        chain(c, depth + 1, seen)

for e in exprs or []:
    cn = e.get_class().get_name()
    d = desc(e)
    if cn in ("MaterialExpressionTime",) or "Gerstner" in d or "GetWaterTime" in d or "WaterTextureWaves" in d or "Custom" in cn:
        print("=====", d)
        chain(e, 0, set())
# what feeds the material attributes output (WPO)
print("===== material outputs")
for prop in ["MP_MATERIAL_ATTRIBUTES", "MP_WORLD_POSITION_OFFSET"]:
    try:
        n = mel.get_material_property_input_node(m, getattr(unreal.MaterialProperty, prop))
        print(prop, desc(n) if n else None)
    except Exception as e:
        print(prop, "?", str(e)[:80])
