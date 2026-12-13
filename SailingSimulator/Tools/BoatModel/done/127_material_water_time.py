# Water_Material_VR: the final World Position Offset / Normal come from a ComputeGerstnerWaves call whose Time input is a plain
# Time node (game clock). The physics uses the water clock (GetWaterTime / MPC_Water), so drawn and physical waves drift apart.
# Feed that call from the material's existing GetWaterTime node instead, remove the now unused Time node, recompile and save.
# Backup of the asset: _backup_before_claude_2026-12-13/Water_Material_VR.uasset
import unreal
mel = unreal.MaterialEditingLibrary
PATH = "/Game/materials/Water_Material_VR"
m = unreal.load_asset(PATH)

nodes = {}
def walk(e):
    if e is None or e.get_name() in nodes:
        return
    nodes[e.get_name()] = e
    for x in mel.get_inputs_for_material_expression(m, e):
        walk(x)
walk(mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_MATERIAL_ATTRIBUTES))

out_node = nodes["MaterialExpressionSetMaterialAttributes_1"]
gerstner = nodes["MaterialExpressionMaterialFunctionCall_21"]
time_node = nodes["MaterialExpressionTime_1"]
water_time = nodes["MaterialExpressionMaterialFunctionCall_12"]
assert "ComputeGerstnerWaves" in gerstner.get_editor_property("material_function").get_path_name()
assert "GetWaterTime" in water_time.get_editor_property("material_function").get_path_name()

def input_of(node, pin):
    names = mel.get_material_expression_input_names(node)
    ins = mel.get_inputs_for_material_expression(m, node)
    return ins[names.index(pin)]

print("before: final waves Time input =", input_of(gerstner, "Time").get_name())
assert input_of(gerstner, "Time") == time_node
ok = mel.connect_material_expressions(water_time, "", gerstner, "Time")
print("connect GetWaterTime -> final waves Time:", ok)
assert ok
assert input_of(gerstner, "Time") == water_time, "connection did not take"
# the old Time node now feeds nothing: delete it
still_used = any(time_node in mel.get_inputs_for_material_expression(m, n) for n in nodes.values() if n != time_node)
if not still_used:
    mel.delete_material_expression(m, time_node)
    print("unused Time node removed")
mel.recompile_material(m)
print("after: final waves Time input =", input_of(gerstner, "Time").get_name(), "| Use Depth Attenuation =", input_of(gerstner, "Use Depth Attenuation").get_editor_property("value"))
assert unreal.EditorAssetLibrary.save_loaded_asset(m, False), "could not save"
print("saved. ALL DONE")
