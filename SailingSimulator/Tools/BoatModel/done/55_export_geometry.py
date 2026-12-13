# Read-only: writes the triangles of the boat meshes (polygon id, material group, 3 corners) to results/geom_<mesh>.json
# so that the facing of every polygon can be tested outside the editor; and lists the parameters of the Interchange PBR material.
import unreal, os, json
FOLDER = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull/"
RES = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel", "results")
for name in ("SM_Hull", "SM_MastOnly", "SM_Boom", "SM_Wheel", "SM_MainSail"):
    sm = unreal.EditorAssetLibrary.load_asset(FOLDER + name)
    d = sm.get_static_mesh_description(0)
    n = d.get_polygon_count()
    out = []
    i = seen = 0
    cache = {}
    while seen < n and i < 4 * n + 1000:
        p = unreal.PolygonID(i)
        if d.is_polygon_valid(p):
            ids = [d.get_vertex_instance_vertex(vi).id_value for vi in d.get_polygon_vertex_instances(p)]
            pts = []
            for k in ids:
                if k not in cache:
                    q = d.get_vertex_position(unreal.VertexID(k))
                    cache[k] = [round(float(q.x), 4), round(float(q.y), 4), round(float(q.z), 4)]
                pts.append(cache[k])
            out.append([i, d.get_polygon_polygon_group(p).id_value, ids, pts])
            seen += 1
        i += 1
    with open(os.path.join(RES, "geom_%s.json" % name), "w") as f:
        json.dump(out, f)
    print(name, "polygons written:", len(out))

mel = unreal.MaterialEditingLibrary
for path in ("/InterchangeAssets/Materials/PBRSurfaceMaterial", "/InterchangeAssets/Materials/PBRSurfaceMaterial.PBRSurfaceMaterial"):
    m = unreal.load_asset(path)
    if m:
        print("PBR parent:", m.get_path_name(), m.get_class().get_name())
        for fn in ("get_vector_parameter_names", "get_scalar_parameter_names", "get_texture_parameter_names", "get_static_switch_parameter_names"):
            try:
                print(" ", fn, [str(x) for x in getattr(mel, fn)(m)])
            except Exception as e:
                print(" ", fn, "?", e)
        break
ar = unreal.AssetRegistryHelpers.get_asset_registry()
print("Interchange materials:", sorted(str(a.package_name) for a in ar.get_assets_by_path("/InterchangeAssets/Materials", True)))
