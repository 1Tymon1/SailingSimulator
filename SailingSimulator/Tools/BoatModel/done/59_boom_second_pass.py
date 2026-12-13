# Second pass on SM_Boom: the 69 triangles that a 9-ray test still finds facing into the tube (where the vang joins
# the boom, at the gooseneck end and at the vang foot) are turned round as well. Normals are recomputed by the build.
import unreal
IDS = [1095, 1096, 1097, 1098, 1099, 1101, 1133, 1134, 1140, 1151, 1157, 1158, 1164, 1165, 1174, 1175, 1190, 1192, 1193, 1194, 1195, 1197, 1428, 1438, 1452, 1453, 1454, 1457, 1458, 1459, 1461, 1462, 1463, 1465, 1466, 1468, 1471, 1473, 1474, 1479, 1480, 1483, 1484, 1706, 1707, 1708, 1709, 1710, 1711, 1712, 1713, 1729, 1730, 1731, 1732, 1735, 1736, 1737, 1738, 1740, 1742, 1743, 1744, 1745, 1746, 1747, 1748, 1749, 1751]
sm = unreal.EditorAssetLibrary.load_asset("/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull/SM_Boom")
d = sm.get_static_mesh_description(0)
for i in IDS:
    if not d.is_polygon_valid(unreal.PolygonID(i)):
        raise RuntimeError("polygon %d does not exist" % i)
for i in IDS:
    d.reverse_polygon_facing(unreal.PolygonID(i))
sm.build_from_static_mesh_descriptions([d], False, False)
ses = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
bs = ses.get_lod_build_settings(sm, 0)
print("recompute normals still on:", bs.get_editor_property("recompute_normals"), bs.get_editor_property("recompute_tangents"))
if not bs.get_editor_property("recompute_normals"):
    bs.set_editor_property("recompute_normals", True)
    bs.set_editor_property("recompute_tangents", True)
    ses.set_lod_build_settings(sm, 0, bs)
if not unreal.EditorAssetLibrary.save_loaded_asset(sm, False):
    raise RuntimeError("could not save SM_Boom")
print("SM_Boom: %d more triangles turned round, saved" % len(IDS))
