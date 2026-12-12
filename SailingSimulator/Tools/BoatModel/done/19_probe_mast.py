# Read-only: looks at the mesh data of SM_Mast and works out which polygons are the mast and which are boom + vang + mainsail.
import unreal

FOLDER = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull"
sm = unreal.EditorAssetLibrary.load_asset(FOLDER + "/SM_Mast")
desc = sm.get_static_mesh_description(0)
print("polygons", desc.get_polygon_count(), "vertices", desc.get_vertex_count(),
      "vertex instances", desc.get_vertex_instance_count(), "groups", desc.get_polygon_group_count())

def make_id(cls, i):
    tries = []
    for how in ("pos", "kw", "text"):
        try:
            if how == "pos":
                x = cls(i)
            elif how == "kw":
                x = cls(id_value=i)
            else:
                x = cls()
                x.import_text("(IDValue=%d)" % i)
            if x.id_value == i:
                return x, how
            tries.append(how + ": wrong value")
        except Exception as e:
            tries.append(how + ": " + str(e)[:120])
    raise RuntimeError("cannot make %s: %s" % (cls.__name__, tries))

pid, how = make_id(unreal.PolygonID, 3)
print("PolygonID made by", how)
vid, how2 = make_id(unreal.VertexID, 3)
print("VertexID made by", how2)

n = desc.get_polygon_count()
valid = [i for i in range(n) if desc.is_polygon_valid(make_id(unreal.PolygonID, i)[0])]
print("valid polygon ids 0..n-1:", len(valid))

pos = {}
polys = {}
groups = {}
for i in valid:
    p = make_id(unreal.PolygonID, i)[0]
    vs = desc.get_polygon_vertices(p)
    ids = [v.id_value for v in vs]
    for v, k in zip(vs, ids):
        if k not in pos:
            pos[k] = desc.get_vertex_position(v)
    polys[i] = ids
    groups[i] = desc.get_polygon_polygon_group(p).id_value
print("groups used", sorted(set(groups.values())), "count per group", {g: list(groups.values()).count(g) for g in set(groups.values())})
xs = [q.x for q in pos.values()]; ys = [q.y for q in pos.values()]; zs = [q.z for q in pos.values()]
print("bounds", round(min(xs), 2), round(min(ys), 2), round(min(zs), 2), round(max(xs), 2), round(max(ys), 2), round(max(zs), 2))

ring = set(k for k, q in pos.items() if abs(q.z - 248.3) < 6.0 and -189.6 < q.y < -178.4 and abs(q.x) < 7.5)
print("ring vertices", len(ring))

parent = {}
def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a
for i, ids in polys.items():
    rest = [k for k in ids if k not in ring]
    if not rest:
        continue
    for k in rest[1:]:
        a, b = find(rest[0]), find(k)
        if a != b:
            parent[a] = b
comp = {}
for i, ids in polys.items():
    rest = [k for k in ids if k not in ring]
    key = find(rest[0]) if rest else ("ring", i)
    comp.setdefault(key, []).append(i)
for key, pl in comp.items():
    vk = set(k for i in pl for k in polys[i])
    P = [pos[k] for k in vk]
    print("component: polygons %d groups %s x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f" % (
        len(pl), sorted(set(groups[i] for i in pl)),
        min(q.x for q in P), max(q.x for q in P), min(q.y for q in P), max(q.y for q in P), min(q.z for q in P), max(q.z for q in P)))

# mast axis from the lower mast box (z 130..200)
low = [q for q in pos.values() if 130 < q.z < 200 and q.y < -175]
print("mast box x %.3f..%.3f y %.3f..%.3f" % (min(q.x for q in low), max(q.x for q in low), min(q.y for q in low), max(q.y for q in low)))
print("material slots", [str(m.get_editor_property("material_slot_name")) + "=" + (m.get_editor_property("material_interface").get_name() if m.get_editor_property("material_interface") else "None") for m in sm.get_editor_property("static_materials")])
for g in sorted(set(groups.values())):
    print("group", g, "slot name", desc.get_polygon_group_material_slot_name(make_id(unreal.PolygonGroupID, g)[0]) if hasattr(desc, "get_polygon_group_material_slot_name") else "?")
