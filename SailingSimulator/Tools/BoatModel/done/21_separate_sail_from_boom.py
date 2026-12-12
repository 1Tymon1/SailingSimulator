# Splits SM_Boom_MainSail into SM_Boom (boom + vang) and SM_MainSail (the sail cloth), both with their origin on
# the mast axis. In BP_SailingBoat_v2: MainSailBoom -> SM_Boom, new MainSail (under MainSailPivot) -> SM_MainSail.
# The code mirrors only MainSail so that the belly of the sail is always on the leeward side.
import unreal

FOLDER = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull"
BP_PATH = "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2"
SRC = FOLDER + "/SM_Boom_MainSail"
BOOM = FOLDER + "/SM_Boom"
SAIL = FOLDER + "/SM_MainSail"

class Abort(Exception):
    pass

def save(asset):
    if not unreal.EditorAssetLibrary.save_loaded_asset(asset, False):
        raise Abort("could not save " + asset.get_path_name())

eal = unreal.EditorAssetLibrary
for p in (BOOM, SAIL):
    if eal.does_asset_exist(p):
        raise Abort(p + " already exists")
src = eal.load_asset(SRC)
d0 = src.get_static_mesh_description(0)
by_group = {}
for i in range(2176):
    p = unreal.PolygonID(i)
    if d0.is_polygon_valid(p):
        by_group.setdefault(d0.get_polygon_polygon_group(p).id_value, []).append(i)
print("polygons per group", {g: len(v) for g, v in by_group.items()})
if sorted(by_group.keys()) != [0, 1] or len(by_group[0]) != 1176 or len(by_group[1]) != 136:
    raise Abort("SM_Boom_MainSail is not what job 20 made")

def build(path, delete):
    name = path.rsplit("/", 1)[1]
    sm = eal.duplicate_asset(SRC, path)
    if not sm:
        raise Abort("could not create " + path)
    d = sm.get_static_mesh_description(0)
    edges, instances, groups = set(), set(), set()
    for i in delete:
        e, vi, g = d.delete_polygon(unreal.PolygonID(i))
        edges.update(x.id_value for x in e)
        instances.update(x.id_value for x in vi)
        groups.update(x.id_value for x in g)
    verts = set()
    for k in instances:
        verts.update(x.id_value for x in d.delete_vertex_instance(unreal.VertexInstanceID(k)))
    for k in edges:
        verts.update(x.id_value for x in d.delete_edge(unreal.EdgeID(k)))
    for k in groups:
        d.delete_polygon_group(unreal.PolygonGroupID(k))
    for k in verts:
        v = unreal.VertexID(k)
        if d.is_vertex_valid(v) and d.is_vertex_orphaned(v):
            d.delete_vertex(v)
    print("%s: polygons %d, vertices %d, groups %d" % (name, d.get_polygon_count(), d.get_vertex_count(), d.get_polygon_group_count()))
    sm.build_from_static_mesh_descriptions([d], False, False)
    b = sm.get_bounding_box()
    print("%s bounds (%.1f, %.1f, %.1f) - (%.1f, %.1f, %.1f)" % (name, b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))
    try:
        ses = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        print("%s section 0 uses material slot %s" % (name, ses.get_lod_material_slot(sm, 0, 0)))
    except Exception as ex:
        print("material slot check not available: " + str(ex)[:100])
    return sm, b

boom_sm, bb = build(BOOM, by_group[1])
if not (bb.max.x < 9 and bb.max.y > 600 and bb.min.z < -100 and bb.max.z < 20):
    raise Abort("SM_Boom has unexpected bounds")
sail_sm, sb = build(SAIL, by_group[0])
if not (sb.max.x > 80 and sb.max.z > 1600 and sb.min.z > -5):
    raise Abort("SM_MainSail has unexpected bounds")
save(boom_sm)
save(sail_sm)

bp = eal.load_asset(BP_PATH)
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary

def gather():
    found = {}
    for h in sub.k2_gather_subobject_data_for_blueprint(bp):
        dd = lib.get_data(h)
        nm = str(lib.get_variable_name(dd))
        if nm not in found:
            found[nm] = (h, dd)
    return found

c = gather()
if "MainSailPivot" not in c or "MainSailBoom" not in c:
    raise Abort("MainSailPivot / MainSailBoom missing")
if "MainSail" in c:
    raise Abort("MainSail already exists")
lib.get_object_for_blueprint(c["MainSailBoom"][1], bp).set_editor_property("static_mesh", boom_sm)

params = unreal.AddNewSubobjectParams(parent_handle=c["MainSailPivot"][0], new_class=unreal.StaticMeshComponent, blueprint_context=bp)
result = sub.add_new_subobject(params)
handle, fail = (result if isinstance(result, tuple) else (result, ""))
if not lib.is_handle_valid(handle):
    raise Abort("could not add MainSail: " + str(fail))
if not sub.rename_subobject(handle, unreal.Text("MainSail")):
    raise Abort("could not rename to MainSail")
c = gather()
sail = lib.get_object_for_blueprint(c["MainSail"][1], bp)
sail.set_editor_property("static_mesh", sail_sm)
sail.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
sail.set_editor_property("relative_rotation", unreal.Rotator(0, 0, 0))
sail.set_editor_property("relative_scale3d", unreal.Vector(1, 1, 1))
sail.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
sail.set_collision_profile_name("NoCollision")
sail.set_editor_property("can_character_step_up_on", unreal.CanBeCharacterBase.ECB_NO)
sail.set_editor_property("generate_overlap_events", False)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
save(bp)
print("Blueprint: MainSailBoom = SM_Boom, MainSail = SM_MainSail; compiled and saved")

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
boats = [a for a in actors if a.get_class().get_path_name() == BP_PATH + ".BP_SailingBoat_v2_C"]
if len(boats) != 1:
    raise Abort("expected one boat in the level")
found = {x.get_name(): x for x in boats[0].get_components_by_class(unreal.StaticMeshComponent)}
for nm, mesh in (("MainSailBoom", "SM_Boom"), ("MainSail", "SM_MainSail"), ("Mast", "SM_MastOnly")):
    if nm not in found or found[nm].get_editor_property("static_mesh").get_name() != mesh:
        raise Abort("the boat in the level has no " + nm + " with " + mesh)
if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level():
    raise Abort("could not save the level")
print("level saved")

print("SM_Boom_MainSail is no longer used by the Blueprint")
