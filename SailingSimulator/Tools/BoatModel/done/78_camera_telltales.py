# 1. Desktop camera of BP_Character: the pivot that follows the mouse goes up to eye height and the camera sits on it
#    without the 30 deg downward tilt, so the view turns in place and looks exactly where the mouse aims.
#    (In VR the code puts the pivot on the floor and the camera at the headset, as before.)
# 2. Six string telltales hanging from the upper lifelines (3 per side, red to port, green to starboard). Their pivots carry
#    the tag "WindIndicator", so the boat code turns them exactly like the masthead flag.
import unreal

CHAR_BP = "/Game/Movement/PlayerMovement/BP_Character"
BOAT_BP = "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2"
FOLDER = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull"
EYE_Z = 52.553555          # eye height above the capsule centre (as set in job 52)
EYE_FWD = 10.0             # eyes slightly in front of the body axis
LEN, WID = 30.0, 2.5       # telltale ribbon, cm
# starboard upper lifeline (x, y, z) in boat space; port is the mirror
POINTS = [(190.1, -190.0, 141.8), (219.9, 90.0, 132.1), (201.4, 380.0, 126.6)]

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
ses = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary

class Abort(Exception):
    pass

def save(a):
    if not eal.save_loaded_asset(a, False):
        raise Abort("could not save " + a.get_path_name())

def gather(bp):
    found = {}
    for h in sub.k2_gather_subobject_data_for_blueprint(bp):
        dd = lib.get_data(h)
        nm = str(lib.get_variable_name(dd))
        if nm not in found:
            found[nm] = (h, lib.get_object_for_blueprint(dd, bp))
    return found

def add(bp, parent_handle, cls, name):
    res = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=parent_handle, new_class=cls, blueprint_context=bp))
    handle, fail = (res if isinstance(res, tuple) else (res, ""))
    if not lib.is_handle_valid(handle) or not sub.rename_subobject(handle, unreal.Text(name)):
        raise Abort("could not add %s: %s" % (name, fail))
    return handle, lib.get_object_for_blueprint(lib.get_data(handle), bp)

# ---------------------------------------------------------------- 1. camera
cbp = eal.load_asset(CHAR_BP)
cc = gather(cbp)
pivot, cam = cc["CameraPivot"][1], cc["Camera"][1]
cl = cam.get_editor_property("relative_location")
cr = cam.get_editor_property("relative_rotation")
print("before: pivot %s, camera (%.2f, %.2f, %.2f) pitch %.1f" % (pivot.get_editor_property("relative_location"), cl.x, cl.y, cl.z, cr.pitch))
if abs(float(cl.z) - EYE_Z) > 0.01 or abs(float(cr.pitch) + 30.0) > 0.01:
    raise Abort("camera is not as expected")
pivot.set_editor_property("relative_location", unreal.Vector(0.0, 0.0, EYE_Z))
cam.set_editor_property("relative_location", unreal.Vector(EYE_FWD, 0.0, 0.0))
cam.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
unreal.BlueprintEditorLibrary.compile_blueprint(cbp)
save(cbp)
cc = gather(cbp)
print("after: pivot %s, camera %s %s" % (cc["CameraPivot"][1].get_editor_property("relative_location"),
      cc["Camera"][1].get_editor_property("relative_location"), cc["Camera"][1].get_editor_property("relative_rotation")))

# ---------------------------------------------------------------- 2a. telltale mesh and materials
if eal.does_asset_exist(FOLDER + "/SM_Telltale"):
    raise Abort("SM_Telltale already exists")
parent = eal.load_asset(FOLDER + "/M_BoatSurface")
def make_mi(name, col):
    mi = tools.create_asset(name, FOLDER, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, parent)
    mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(col[0], col[1], col[2], 1.0))
    mel.set_material_instance_scalar_parameter_value(mi, "Roughness", 0.8)
    mel.set_material_instance_scalar_parameter_value(mi, "Specular", 0.3)
    mel.set_material_instance_scalar_parameter_value(mi, "Metallic", 0.0)
    mel.update_material_instance(mi)
    save(mi)
    return mi
red = make_mi("Telltale_port", (0.60, 0.02, 0.02))
green = make_mi("Telltale_starboard", (0.02, 0.45, 0.06))

sm = tools.create_asset("SM_Telltale", FOLDER, unreal.StaticMesh, None)
d = unreal.StaticMesh.create_static_mesh_description(sm)
pg = d.create_polygon_group()
d.set_polygon_group_material_slot_name(pg, "Telltale")
corners = {"TL": (0.0, WID / 2), "TR": (LEN, WID / 2), "BR": (LEN, -WID / 2), "BL": (0.0, -WID / 2)}
def face(y, order):
    vis = []
    for key in order:
        x, z = corners[key]
        v = d.create_vertex()
        d.set_vertex_position(v, unreal.Vector(x, y, z))
        vi = d.create_vertex_instance(v)
        d.set_vertex_instance_uv(vi, unreal.Vector2D(x / LEN, (WID / 2 - z) / WID), 0)
        vis.append(vi)
    d.create_triangle(pg, [vis[0], vis[1], vis[2]])
    d.create_triangle(pg, [vis[0], vis[2], vis[3]])
face(+0.1, ["TL", "BL", "BR", "TR"])
face(-0.1, ["TL", "TR", "BR", "BL"])
sm.build_from_static_mesh_descriptions([d], False, False)
sm.set_editor_property("static_materials", [unreal.StaticMaterial(material_interface=red, material_slot_name="Telltale")])
bs = ses.get_lod_build_settings(sm, 0)
bs.set_editor_property("recompute_normals", True)
bs.set_editor_property("recompute_tangents", True)
ses.set_lod_build_settings(sm, 0, bs)
b = sm.get_bounding_box()
if abs(b.max.x - LEN) > 0.1 or abs(b.max.z - WID / 2) > 0.1:
    raise Abort("SM_Telltale has the wrong shape")
save(sm)
print("SM_Telltale %.0f x %.1f cm, materials Telltale_port (red) / Telltale_starboard (green)" % (LEN, WID))

# ---------------------------------------------------------------- 2b. telltales on the boat
bp = eal.load_asset(BOAT_BP)
c = gather(bp)
if any(n.startswith("Telltale_") for n in c):
    raise Abort("telltales already exist")
made = []
for side, sign, mat in (("S", 1.0, green), ("P", -1.0, red)):
    for i, (x, y, z) in enumerate(POINTS):
        name = "Telltale_%s%d" % (side, i + 1)
        h, piv = add(bp, c["BoatMesh"][0], unreal.SceneComponent, name)
        piv.set_editor_property("relative_location", unreal.Vector(sign * x, y, z - 2.0))   # just under the lifeline
        piv.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        piv.set_editor_property("component_tags", ["WindIndicator"])
        _, rib = add(bp, h, unreal.StaticMeshComponent, name + "_Ribbon")
        rib.set_editor_property("static_mesh", sm)
        rib.set_editor_property("override_materials", [mat])
        rib.set_editor_property("relative_location", unreal.Vector(0.3, 0.0, 0.0))
        rib.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        rib.set_collision_profile_name("NoCollision")
        rib.set_editor_property("can_character_step_up_on", unreal.CanBeCharacterBase.ECB_NO)
        rib.set_editor_property("generate_overlap_events", False)
        rib.set_editor_property("cast_shadow", False)
        made.append(name)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
save(bp)
print("Blueprint: telltales", made)

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
boat = [a for a in eas.get_all_level_actors() if a.get_class().get_path_name() == BOAT_BP + ".BP_SailingBoat_v2_C"][0]
comps = {x.get_name(): x for x in boat.get_components_by_class(unreal.SceneComponent)}
tagged = [n for n in made if n in comps and comps[n].component_has_tag("WindIndicator")]
print("level boat: %d telltales with the WindIndicator tag" % len(tagged))
if len(tagged) != 6:
    raise Abort("the boat in the level does not have the 6 tagged telltales")
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("ALL DONE")
