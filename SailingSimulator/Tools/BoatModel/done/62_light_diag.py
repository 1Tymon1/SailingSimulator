# Read-only: what feeds Ambient Occlusion and Base Color in the Interchange PBR parent, and the sky light / sun settings.
import unreal
mel = unreal.MaterialEditingLibrary
m = unreal.load_asset("/InterchangeAssets/Materials/PBRSurfaceMaterial_MR")

def walk(node, depth=0, seen=None):
    seen = seen or set()
    if node is None or depth > 6 or node in seen:
        return
    seen.add(node)
    extra = ""
    for prop in ("parameter_name", "function", "r", "constant", "texture"):
        try:
            v = node.get_editor_property(prop)
            extra += " %s=%s" % (prop, v.get_name() if hasattr(v, "get_name") else v)
        except Exception:
            pass
    print("  " * depth + node.get_class().get_name() + extra)
    try:
        for child in mel.get_inputs_for_material_expression(m, node):
            walk(child, depth + 1, seen)
    except Exception as e:
        print("  " * depth + "  (inputs: %s)" % e)

for prop in ("MP_AMBIENT_OCCLUSION", "MP_BASE_COLOR", "MP_METALLIC", "MP_ROUGHNESS"):
    print("==", prop)
    try:
        walk(mel.get_material_property_input_node(m, getattr(unreal.MaterialProperty, prop)))
    except Exception as e:
        print("  ?", e)
print("material attributes used:", m.get_editor_property("use_material_attributes"))
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in eas.get_all_level_actors():
    cn = a.get_class().get_name()
    if cn == "SkyLight":
        c = a.get_editor_property("light_component")
        print("SkyLight: intensity %.2f source %s real-time capture %s cubemap %s lower hemisphere black %s visible %s" % (
            c.get_editor_property("intensity"), c.get_editor_property("source_type"), c.get_editor_property("real_time_capture"),
            c.get_editor_property("cubemap"), c.get_editor_property("lower_hemisphere_is_black"), c.is_visible()))
    if cn == "DirectionalLight":
        c = a.get_editor_property("light_component")
        print("Sun: intensity %.2f rotation %s atmosphere sun %s" % (c.get_editor_property("intensity"), a.get_actor_rotation(), c.get_editor_property("atmosphere_sun_light")))
    if "PostProcess" in cn or "Fog" in cn or "Sky" in cn:
        print("actor", cn, a.get_name())
