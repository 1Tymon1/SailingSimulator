# Read-only: for each boat mesh, which way its closed parts face (signed volume of each connected part, same sign
# as the hull body = outwards), and the material slots with their parent material and parameters.
import unreal
FOLDER = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull/"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary

def analyse(name):
    sm = eal.load_asset(FOLDER + name)
    d = sm.get_static_mesh_description(0)
    n = d.get_polygon_count()
    polys, pos, group = {}, {}, {}
    i = seen = 0
    while seen < n and i < 4 * n + 1000:
        p = unreal.PolygonID(i)
        if d.is_polygon_valid(p):
            vis = d.get_polygon_vertex_instances(p)
            ids = [d.get_vertex_instance_vertex(vi).id_value for vi in vis]
            polys[i] = ids
            group[i] = d.get_polygon_polygon_group(p).id_value
            for k in ids:
                if k not in pos:
                    q = d.get_vertex_position(unreal.VertexID(k))
                    pos[k] = (float(q.x), float(q.y), float(q.z))
            seen += 1
        i += 1
    par = {}
    def f(a):
        par.setdefault(a, a)
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for ids in polys.values():
        for k in ids[1:]:
            a, b = f(ids[0]), f(k)
            if a != b:
                par[a] = b
    comps = {}
    for pid, ids in polys.items():
        comps.setdefault(f(ids[0]), []).append(pid)
    print("== %s: %d polygons, %d parts; material slots:" % (name, n, len(comps)))
    for si, m in enumerate(sm.get_editor_property("static_materials")):
        mi = m.get_editor_property("material_interface")
        print("   slot %d %s -> %s" % (si, m.get_editor_property("material_slot_name"), mi.get_name() if mi else None))
    rows = []
    for pl in comps.values():
        vol = 0.0
        for pid in pl:
            ids = polys[pid]
            a = pos[ids[0]]
            for k in range(1, len(ids) - 1):
                b, c = pos[ids[k]], pos[ids[k + 1]]
                vol += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
        P = [pos[k] for pid in pl for k in polys[pid]]
        rows.append((len(pl), sorted(set(group[pid] for pid in pl)), vol,
                     tuple(round(min(p[j] for p in P)) for j in range(3)), tuple(round(max(p[j] for p in P)) for j in range(3))))
    for r in sorted(rows, key=lambda r: -r[0])[:30]:
        print("   part: %5d polygons groups %s signed volume %14.1f  bounds %s..%s" % r)

for nm in ("SM_Hull", "SM_MastOnly", "SM_Boom", "SM_MainSail", "SM_Wheel"):
    analyse(nm)

mi = eal.load_asset(FOLDER + "Material_026")
print("\nMaterial_026 class", mi.get_class().get_name(), "parent", mi.get_editor_property("parent").get_path_name() if mi.get_editor_property("parent") else None)
for fn in ("get_vector_parameter_names", "get_scalar_parameter_names", "get_texture_parameter_names", "get_static_switch_parameter_names"):
    try:
        print(" ", fn, [str(x) for x in getattr(mel, fn)(mi)])
    except Exception as e:
        print(" ", fn, "?", e)
for k in range(26, 41):
    m = eal.load_asset(FOLDER + "Material_%03d" % k)
    vals = {}
    for pn in [str(x) for x in mel.get_vector_parameter_names(m)]:
        c = mel.get_material_instance_vector_parameter_value(m, pn)
        vals[pn] = "(%.2f %.2f %.2f %.2f)" % (c.r, c.g, c.b, c.a)
    for pn in [str(x) for x in mel.get_scalar_parameter_names(m)]:
        vals[pn] = "%.2f" % mel.get_material_instance_scalar_parameter_value(m, pn)
    tex = {}
    for pn in [str(x) for x in mel.get_texture_parameter_names(m)]:
        t = mel.get_material_instance_texture_parameter_value(m, pn)
        if t:
            tex[pn] = t.get_name()
    bpo = m.get_editor_property("base_property_overrides")
    print("Material_%03d %s textures %s two-sided override %s/%s blend %s" % (k, vals, tex, bpo.get_editor_property("override_two_sided"), bpo.get_editor_property("two_sided"), bpo.get_editor_property("blend_mode")))
