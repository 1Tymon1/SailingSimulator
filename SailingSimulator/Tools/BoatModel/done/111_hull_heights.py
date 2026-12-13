# Read-only: height range of each material section of SM_Hull in boat space (to see where the canoe body ends and the keel starts),
# and the hull's half-beam at several heights.
import unreal
mesh = unreal.load_asset("/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull/SM_Hull")
n = mesh.get_num_sections(0)
mats = mesh.get_editor_property("static_materials")
for s in range(n):
    r = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, s)
    verts = r[0]
    if not verts:
        continue
    zs = [v.z for v in verts]; xs = [abs(v.x) for v in verts]; ys = [v.y for v in verts]
    slot = mesh.get_editor_property("static_materials")[s].get_editor_property("material_slot_name") if s < len(mats) else "?"
    print("section %d %-22s verts %5d  z %7.1f .. %7.1f   |x| max %6.1f   y %7.1f .. %7.1f" % (s, slot, len(verts), min(zs), max(zs), max(xs), min(ys), max(ys)))
    if str(slot) == "Hull_and_deck":
        for z in range(-200, 120, 20):
            band = [abs(v.x) for v in verts if z - 10 <= v.z < z + 10]
            yb = [v.y for v in verts if z - 10 <= v.z < z + 10]
            if band:
                print("    z %5d: half-beam %6.1f  length %6.1f .. %6.1f" % (z, max(band), min(yb), max(yb)))
