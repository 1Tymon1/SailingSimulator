# Fixes the inside-out parts of the boat and gives the model realistic materials.
#  - SM_Boom: the boom tube was modelled inside out (its faces point into the tube); the 643 boom triangles found by a
#    ray test are turned round. The vang, which is joined to it, was right and is left as it is.
#  - SM_Wheel: rim and spokes (material groups 1 and 2) were inside out; all their triangles are turned round. Hub is right.
#  - Both meshes get "recompute normals / tangents" so the shading follows the corrected faces.
#  - Material_026..040 are moved from the FBX Phong material to the Interchange metal/roughness PBR material with colours
#    per part; the two sails become two-sided (they are single surfaces).
import unreal

FOLDER = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull/"
BOOM_FLIP = [864, 865, 866, 867, 868, 869, 870, 871, 872, 873, 874, 875, 876, 877, 878, 879, 880, 881, 882, 883, 884, 885, 886, 887, 888, 889, 890, 891, 892, 893, 894, 895, 896, 897, 898, 899, 900, 901, 902, 903, 904, 905, 906, 907, 908, 909, 910, 911, 912, 913, 914, 915, 916, 917, 918, 919, 920, 921, 922, 923, 924, 925, 926, 927, 928, 929, 930, 931, 932, 933, 934, 935, 936, 937, 938, 939, 940, 941, 942, 943, 944, 945, 946, 947, 948, 949, 950, 951, 952, 953, 954, 955, 956, 957, 958, 959, 960, 961, 962, 963, 964, 965, 966, 967, 968, 969, 970, 971, 972, 973, 974, 975, 976, 977, 978, 979, 980, 981, 982, 983, 984, 985, 986, 987, 988, 989, 990, 991, 992, 993, 994, 995, 996, 997, 998, 999, 1000, 1001, 1002, 1003, 1004, 1005, 1006, 1007, 1008, 1009, 1010, 1011, 1012, 1013, 1014, 1015, 1016, 1017, 1018, 1019, 1020, 1021, 1022, 1023, 1024, 1025, 1026, 1027, 1028, 1029, 1030, 1031, 1032, 1033, 1034, 1035, 1036, 1037, 1038, 1039, 1040, 1041, 1042, 1043, 1044, 1045, 1046, 1047, 1048, 1049, 1050, 1051, 1052, 1053, 1054, 1055, 1056, 1057, 1058, 1059, 1060, 1061, 1062, 1063, 1064, 1065, 1066, 1067, 1068, 1069, 1070, 1071, 1072, 1073, 1074, 1075, 1076, 1077, 1078, 1079, 1080, 1081, 1082, 1083, 1084, 1085, 1086, 1087, 1088, 1089, 1090, 1091, 1092, 1093, 1094, 1100, 1102, 1103, 1104, 1105, 1106, 1107, 1108, 1109, 1110, 1111, 1112, 1113, 1114, 1115, 1116, 1117, 1118, 1119, 1120, 1121, 1122, 1123, 1124, 1125, 1126, 1127, 1129, 1131, 1133, 1134, 1136, 1138, 1140, 1141, 1142, 1143, 1144, 1145, 1146, 1147, 1148, 1149, 1150, 1151, 1153, 1157, 1158, 1162, 1164, 1165, 1166, 1167, 1168, 1169, 1170, 1171, 1172, 1173, 1174, 1175, 1188, 1189, 1190, 1191, 1192, 1193, 1194, 1195, 1196, 1197, 1198, 1199, 1416, 1418, 1420, 1423, 1425, 1426, 1428, 1438, 1440, 1441, 1442, 1443, 1444, 1445, 1446, 1447, 1448, 1449, 1450, 1451, 1452, 1453, 1454, 1455, 1459, 1460, 1461, 1462, 1463, 1704, 1705, 1706, 1707, 1708, 1709, 1710, 1711, 1712, 1713, 1714, 1715, 1716, 1727, 1730, 1732, 1733, 1734, 1735, 1737, 1741, 1750, 1752, 1753, 1754, 1755, 1756, 1757, 1758, 1759, 1760, 1761, 1762, 1763, 1764, 1765, 1766, 1767, 1768, 1769, 1770, 1771, 1772, 1773, 1774, 1775, 1776, 1777, 1778, 1779, 1780, 1781, 1782, 1783, 1784, 1785, 1786, 1787, 1788, 1789, 1790, 1791, 1792, 1793, 1794, 1795, 1796, 1797, 1798, 1799, 1800, 1801, 1802, 1803, 1804, 1805, 1806, 1807, 1808, 1809, 1810, 1811, 1812, 1813, 1814, 1815, 1816, 1817, 1818, 1819, 1820, 1821, 1822, 1823, 1824, 1825, 1826, 1827, 1828, 1829, 1830, 1831, 1832, 1833, 1834, 1835, 1836, 1837, 1838, 1839, 1840, 1841, 1842, 1843, 1844, 1845, 1846, 1847, 1848, 1849, 1850, 1851, 1852, 1853, 1854, 1855, 1856, 1857, 1858, 1859, 1860, 1861, 1862, 1863, 1864, 1865, 1866, 1867, 1868, 1869, 1870, 1871, 1872, 1873, 1874, 1875, 1876, 1877, 1878, 1879, 1880, 1881, 1882, 1883, 1884, 1885, 1886, 1887, 1888, 1889, 1890, 1891, 1892, 1893, 1894, 1895, 1896, 1897, 1898, 1899, 1900, 1901, 1902, 1903, 1904, 1905, 1906, 1907, 1908, 1909, 1910, 1911, 1912, 1913, 1914, 1915, 1916, 1917, 1918, 1919, 1920, 1921, 1922, 1923, 1924, 1925, 1926, 1927, 1928, 1929, 1930, 1931, 1932, 1933, 1934, 1935, 1936, 1937, 1938, 1939, 1940, 1941, 1942, 1943, 1944, 1945, 1946, 1947, 1948, 1949, 1950, 1951, 1952, 1953, 1954, 1955, 1956, 1957, 1958, 1959, 1960, 1961, 1962, 1963, 1964, 1965, 1966, 1967, 1968, 1969, 1970, 1971, 1972, 1973, 1974, 1975, 1976, 1977, 1978, 1979, 1980, 1981, 1982, 1983, 1984, 1985, 1986, 1987, 1988, 1989, 1990, 1991, 1992, 1993, 1994, 1995, 1996, 1997, 1998, 1999, 2000, 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026, 2027, 2028, 2029, 2030, 2031, 2032, 2033, 2034, 2035, 2036, 2037, 2038, 2039]
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
ses = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

class Abort(Exception):
    pass

def save(a):
    if not eal.save_loaded_asset(a, False):
        raise Abort("could not save " + a.get_path_name())

def flip(name, pids, expected):
    sm = eal.load_asset(FOLDER + name)
    d = sm.get_static_mesh_description(0)
    if len(pids) != expected:
        raise Abort("%s: %d triangles to flip, expected %d" % (name, len(pids), expected))
    for i in pids:
        p = unreal.PolygonID(i)
        if not d.is_polygon_valid(p):
            raise Abort("%s: polygon %d does not exist" % (name, i))
    before = [d.get_vertex_instance_vertex(vi).id_value for vi in d.get_polygon_vertex_instances(unreal.PolygonID(pids[0]))]
    for i in pids:
        d.reverse_polygon_facing(unreal.PolygonID(i))
    after = [d.get_vertex_instance_vertex(vi).id_value for vi in d.get_polygon_vertex_instances(unreal.PolygonID(pids[0]))]
    print("%s: polygon %d corners %s -> %s" % (name, pids[0], before, after))
    if sorted(before) != sorted(after) or before == after:
        raise Abort(name + ": turning round did not work")
    sm.build_from_static_mesh_descriptions([d], False, False)
    bs = ses.get_lod_build_settings(sm, 0)
    bs.set_editor_property("recompute_normals", True)
    bs.set_editor_property("recompute_tangents", True)
    ses.set_lod_build_settings(sm, 0, bs)
    bs2 = ses.get_lod_build_settings(sm, 0)
    if not (bs2.get_editor_property("recompute_normals") and bs2.get_editor_property("recompute_tangents")):
        raise Abort(name + ": build settings not applied")
    save(sm)
    print("%s: %d triangles turned round, normals recomputed, saved" % (name, len(pids)))

# ---------------------------------------------------------------- geometry
flip("SM_Boom", BOOM_FLIP, 643)
wheel = eal.load_asset(FOLDER + "SM_Wheel")
wd = wheel.get_static_mesh_description(0)
wheel_flip = []
for i in range(3200):
    p = unreal.PolygonID(i)
    if wd.is_polygon_valid(p) and wd.get_polygon_polygon_group(p).id_value in (1, 2):
        wheel_flip.append(i)
flip("SM_Wheel", wheel_flip, 2692)

# ---------------------------------------------------------------- materials
PBR = unreal.load_asset("/InterchangeAssets/Materials/PBRSurfaceMaterial_MR")
if not PBR:
    raise Abort("PBRSurfaceMaterial_MR not found")
STAINLESS = ((0.78, 0.78, 0.78), 1.0, 0.22, 0.5)
# name: (part, base colour (linear), metallic, roughness, specular, two-sided)
LOOK = {
    "Material_026": ("hull and deck: white gelcoat",          (0.70, 0.71, 0.70), 0.0, 0.30, 0.5, False),
    "Material_027": ("cockpit seats: teak",                   (0.30, 0.15, 0.06), 0.0, 0.65, 0.4, False),
    "Material_028": ("windows, hatch: smoked acrylic",        (0.015, 0.018, 0.022), 0.0, 0.08, 0.5, False),
    "Material_029": ("keel: dark antifouling",                (0.025, 0.025, 0.030), 0.0, 0.70, 0.4, False),
    "Material_030": ("lifelines and rudder: light grey",      (0.60, 0.60, 0.60), 0.0, 0.40, 0.5, False),
    "Material_031": ("bowsprit: dark grey",                   (0.03, 0.03, 0.035), 0.0, 0.40, 0.5, False),
    "Material_032": ("wheel pedestal: stainless steel",) + STAINLESS + (False,),
    "Material_033": ("fitting on the cabin top: dark grey",   (0.03, 0.03, 0.03), 0.0, 0.50, 0.5, False),
    "Material_034": ("pulpits and stanchions: stainless",) + STAINLESS + (False,),
    "Material_035": ("jib: sailcloth",                        (0.72, 0.70, 0.64), 0.0, 0.85, 0.3, True),
    "Material_036": ("wheel hub: stainless steel",) + STAINLESS + (False,),
    "Material_037": ("wheel spokes: stainless steel",) + STAINLESS + (False,),
    "Material_038": ("wheel rim: black leather",              (0.02, 0.018, 0.015), 0.0, 0.60, 0.4, False),
    "Material_039": ("mast, boom, vang: aluminium",           (0.85, 0.86, 0.88), 1.0, 0.35, 0.5, False),
    "Material_040": ("mainsail: sailcloth",                   (0.72, 0.70, 0.64), 0.0, 0.85, 0.3, True),
}
for name, (part, col, metal, rough, spec, two) in LOOK.items():
    mi = eal.load_asset(FOLDER + name)
    if not isinstance(mi, unreal.MaterialInstanceConstant):
        raise Abort(name + " is not a material instance")
    mel.clear_all_material_instance_parameters(mi)
    mel.set_material_instance_parent(mi, PBR)
    mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(col[0], col[1], col[2], 1.0))
    mel.set_material_instance_scalar_parameter_value(mi, "Metallic", metal)
    mel.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
    mel.set_material_instance_scalar_parameter_value(mi, "Specular", spec)
    bpo = mi.get_editor_property("base_property_overrides")
    bpo.set_editor_property("override_two_sided", two)
    bpo.set_editor_property("two_sided", two)
    mi.set_editor_property("base_property_overrides", bpo)
    mel.update_material_instance(mi)
    c = mel.get_material_instance_vector_parameter_value(mi, "BaseColor")
    ok = (mi.get_editor_property("parent") == PBR and abs(c.r - col[0]) < 1e-4 and
          abs(mel.get_material_instance_scalar_parameter_value(mi, "Roughness") - rough) < 1e-4 and
          mi.get_editor_property("base_property_overrides").get_editor_property("two_sided") == two)
    if not ok:
        raise Abort(name + ": settings did not stick")
    save(mi)
    print("%s  %-40s colour (%.3f %.3f %.3f) metallic %.1f roughness %.2f%s" % (name, part, col[0], col[1], col[2], metal, rough, "  two-sided" if two else ""))

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
print("lights / sky in the level:", sorted(set(a.get_class().get_name() for a in eas.get_all_level_actors()
      if any(k in a.get_class().get_name() for k in ("Light", "Sky", "Reflection", "Fog", "PostProcess")))))
print("ALL DONE")
