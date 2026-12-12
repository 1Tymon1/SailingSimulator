# Splits the mast model into a fixed mast (SM_MastOnly) and a swinging boom + vang + mainsail (SM_Boom_MainSail),
# whose origin is on the mast axis at the gooseneck, and puts them into BP_SailingBoat_v2:
#   Mast (was MastAndSails)              -> SM_MastOnly
#   MainSailPivot (new, under BoatMesh)  -> scene component on the mast axis; C++ turns it with the sheet and the wind
#   MainSailBoom  (new, under the pivot) -> SM_Boom_MainSail
# SM_Mast itself is left untouched. Stops before changing anything if the mesh is not what was measured.
import unreal

FOLDER = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull"
BP_PATH = "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2"
MAST_ONLY = FOLDER + "/SM_MastOnly"
BOOM = FOLDER + "/SM_Boom_MainSail"
PIVOT = unreal.Vector(0.0, -189.256, 248.3)   # mast axis at the height of the boom, space of BoatMesh (cm)

class Abort(Exception):
    pass

def pid(i):
    return unreal.PolygonID(i)

def save(asset):
    if not unreal.EditorAssetLibrary.save_loaded_asset(asset, False):
        raise Abort("could not save " + asset.get_path_name())

eal = unreal.EditorAssetLibrary
for p in (MAST_ONLY, BOOM):
    if eal.does_asset_exist(p):
        raise Abort(p + " already exists; this job is meant to run once")

src = eal.load_asset(FOLDER + "/SM_Mast")
d0 = src.get_static_mesh_description(0)
n = d0.get_polygon_count()
if n != 2176 or d0.get_vertex_count() != 1121:
    raise Abort("SM_Mast is not the mesh that was measured (%d polygons)" % n)

# ---------------------------------------------------------------- classify the polygons
pos = {}
polys = {}
for i in range(n):
    vs = d0.get_polygon_vertices(pid(i))
    polys[i] = [v.id_value for v in vs]
    for v in vs:
        if v.id_value not in pos:
            pos[v.id_value] = d0.get_vertex_position(v)

# The boom tube runs into the mast tube; the 12 vertices of that joint are left out when looking for connected parts.
ring = set(k for k, q in pos.items() if abs(q.z - 248.3) < 6.0 and -189.6 < q.y < -178.4 and abs(q.x) < 7.5)
if len(ring) != 12:
    raise Abort("joint ring has %d vertices, expected 12" % len(ring))
parent = {}
def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a
for ids in polys.values():
    rest = [k for k in ids if k not in ring]
    for k in rest[1:]:
        a, b = find(rest[0]), find(k)
        if a != b:
            parent[a] = b
comp = {}
for i, ids in polys.items():
    rest = [k for k in ids if k not in ring]
    if not rest:
        raise Abort("a polygon lies only on the joint ring")
    comp.setdefault(find(rest[0]), []).append(i)

mast_polys, swing_polys = [], []
for pl in comp.values():
    max_y = max(pos[k].y for i in pl for k in polys[i])
    (swing_polys if max_y > 100.0 else mast_polys).extend(pl)
print("parts", sorted(len(pl) for pl in comp.values()), "mast", len(mast_polys), "boom+vang+sail", len(swing_polys))
if len(comp) != 3 or len(mast_polys) != 864 or len(swing_polys) != 1312:
    raise Abort("unexpected split")

# ---------------------------------------------------------------- build one mesh from a copy of SM_Mast
def build(path, delete, offset):
    name = path.rsplit("/", 1)[1]
    sm = eal.duplicate_asset(FOLDER + "/SM_Mast", path)
    if not sm:
        raise Abort("could not create " + path)
    d = sm.get_static_mesh_description(0)
    edges, instances, groups = set(), set(), set()
    for i in delete:
        r = d.delete_polygon(pid(i))
        e, vi, g = r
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
    removed = 0
    for k in verts:
        v = unreal.VertexID(k)
        if d.is_vertex_valid(v) and d.is_vertex_orphaned(v):
            d.delete_vertex(v)
            removed += 1
    if offset is not None:
        for k in range(1121):
            v = unreal.VertexID(k)
            if d.is_vertex_valid(v):
                d.set_vertex_position(v, d.get_vertex_position(v) - offset)
    print("%s: polygons %d, vertices %d (removed %d), vertex instances %d, groups %d" % (
        name, d.get_polygon_count(), d.get_vertex_count(), removed, d.get_vertex_instance_count(), d.get_polygon_group_count()))
    sm.build_from_static_mesh_descriptions([d], False, False)
    b = sm.get_bounding_box()
    print("%s bounds (%.1f, %.1f, %.1f) - (%.1f, %.1f, %.1f)" % (name, b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z))
    return sm, b

mast_sm, mb = build(MAST_ONLY, swing_polys, None)
if not (mb.max.y < -170 and mb.max.z > 1870 and mb.min.z < 110):
    raise Abort("SM_MastOnly has unexpected bounds")
boom_sm, bb = build(BOOM, mast_polys, PIVOT)
if not (bb.max.y > 600 and bb.max.x > 80 and bb.min.z < -100 and abs(bb.min.y) < 15):
    raise Abort("SM_Boom_MainSail has unexpected bounds")
save(mast_sm)
save(boom_sm)
print("meshes saved")

# ---------------------------------------------------------------- Blueprint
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

def obj(c, name):
    return lib.get_object_for_blueprint(c[name][1], bp)

def add(c, parent_name, cls, new_name):
    params = unreal.AddNewSubobjectParams(parent_handle=c[parent_name][0], new_class=cls, blueprint_context=bp)
    result = sub.add_new_subobject(params)
    handle, fail = (result if isinstance(result, tuple) else (result, ""))
    if not lib.is_handle_valid(handle):
        raise Abort("could not add " + new_name + ": " + str(fail))
    if not sub.rename_subobject(handle, unreal.Text(new_name)):
        raise Abort("could not rename the new component to " + new_name)

c = gather()
for needed in ("BoatMesh", "MastAndSails"):
    if needed not in c:
        raise Abort("component " + needed + " not found")
for clash in ("Mast", "MainSailPivot", "MainSailBoom"):
    if clash in c:
        raise Abort("component " + clash + " already exists")

if not sub.rename_subobject(c["MastAndSails"][0], unreal.Text("Mast")):
    raise Abort("could not rename MastAndSails to Mast")
c = gather()
mast = obj(c, "Mast")
mast.set_editor_property("static_mesh", mast_sm)
print("Mast: SM_MastOnly")

add(c, "BoatMesh", unreal.SceneComponent, "MainSailPivot")
c = gather()
pivot = obj(c, "MainSailPivot")
pivot.set_editor_property("relative_location", PIVOT)
pivot.set_editor_property("relative_rotation", unreal.Rotator(0, 0, 0))
pivot.set_editor_property("relative_scale3d", unreal.Vector(1, 1, 1))
pivot.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)

add(c, "MainSailPivot", unreal.StaticMeshComponent, "MainSailBoom")
c = gather()
boom = obj(c, "MainSailBoom")
boom.set_editor_property("static_mesh", boom_sm)
boom.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
boom.set_editor_property("relative_rotation", unreal.Rotator(0, 0, 0))
boom.set_editor_property("relative_scale3d", unreal.Vector(1, 1, 1))
boom.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
boom.set_collision_profile_name("NoCollision")
boom.set_editor_property("can_character_step_up_on", unreal.CanBeCharacterBase.ECB_NO)
boom.set_editor_property("generate_overlap_events", False)
print("MainSailPivot + MainSailBoom added")

unreal.BlueprintEditorLibrary.compile_blueprint(bp)
save(bp)
print("Blueprint compiled and saved")

# ---------------------------------------------------------------- the boat in the level
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
boats = [a for a in actors if a.get_class().get_path_name() == BP_PATH + ".BP_SailingBoat_v2_C"]
if len(boats) != 1:
    raise Abort("expected one boat in the level, found %d" % len(boats))
boat = boats[0]
names = {}
for comp_ in boat.get_components_by_class(unreal.SceneComponent):
    names[comp_.get_name()] = comp_
for nm in ("Mast", "MainSailPivot", "MainSailBoom"):
    if nm not in names:
        raise Abort("the boat in the level has no " + nm)
inv = boat.get_editor_property("boat_mesh").get_world_transform()
pl = names["MainSailPivot"].get_world_location()
print("pivot in boat space", inv.inverse_transform_location(pl))
print("boom mesh", names["MainSailBoom"].get_editor_property("static_mesh").get_name(), "mast mesh", names["Mast"].get_editor_property("static_mesh").get_name())
if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level():
    raise Abort("could not save the level")
print("level saved")
