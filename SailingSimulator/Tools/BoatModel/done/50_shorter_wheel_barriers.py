# 1) Player character 16 cm shorter (capsule 176 -> 160 cm), desktop camera lowered by the same 16 cm, PlayerStart 8 cm lower.
# 2) Steering wheel and its pedestal 40 cm forward (the pedestal is moved inside SM_Hull; its walkable collision is kept).
# 3) Invisible barriers along the deck edge (BP_SailingBoat_v2, DeckBarrier_01..19): block only the player (Pawn channel),
#    query-only, so they are not welded into the hull body and change nothing in the boat physics.
# Every step is checked; the job stops before saving anything that does not match.
import unreal

CHAR_BP = "/Game/Movement/PlayerMovement/BP_Character"
BOAT_BP = "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2"
HULL = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull/SM_Hull"
OLD_HALF, NEW_HALF = 88.0, 80.0
SHORTER = 2.0 * (OLD_HALF - NEW_HALF)          # 16 cm
WHEEL_SHIFT = -40.0                              # towards the bow (bow is -Y in boat space)
OLD_PIVOT = (0.0, 461.91, 80.94)
# [x, y, z, half length, half thickness, half height, yaw] in boat space, cm / deg; 11 cm inside the deck edge
WALLS = [[187.22, 426.39, 185.0, 194.79, 5.0, 215.0, -81.313], [213.15, 97.97, 185.0, 145.83, 5.0, 215.0, -91.111], [188.46, -155.42, 185.0, 119.71, 5.0, 215.0, -101.037], [164.21, -279.8, 185.0, 17.02, 5.0, 215.0, -100.984], [159.48, -303.0, 185.0, 16.66, 5.0, 215.0, -102.095], [119.47, -409.01, 185.0, 106.8, 5.0, 215.0, -111.656], [60.33, -549.34, 185.0, 55.56, 5.0, 215.0, -115.255], [30.63, -610.35, 185.0, 22.31, 5.0, 215.0, -118.034], [11.25, -646.72, 185.0, 28.91, 5.0, 215.0, -118.063], [-11.25, -646.72, 185.0, 28.91, 5.0, 215.0, 118.063], [-30.63, -610.35, 185.0, 22.31, 5.0, 215.0, 118.034], [-60.33, -549.34, 185.0, 55.56, 5.0, 215.0, 115.255], [-119.47, -409.01, 185.0, 106.8, 5.0, 215.0, 111.656], [-159.48, -303.0, 185.0, 16.66, 5.0, 215.0, 102.095], [-164.21, -279.8, 185.0, 17.02, 5.0, 215.0, 100.984], [-188.46, -155.42, 185.0, 119.71, 5.0, 215.0, 101.037], [-213.15, 97.97, 185.0, 145.83, 5.0, 215.0, 91.111], [-187.22, 426.39, 185.0, 194.79, 5.0, 215.0, 81.313], [0.0, 614.0, 185.0, 163.55, 5.0, 215.0, 0.0]]

class Abort(Exception):
    pass

eal = unreal.EditorAssetLibrary
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

def near(a, b, tol=0.01):
    return abs(a - b) <= tol

def gather(bp):
    found = {}
    for h in sub.k2_gather_subobject_data_for_blueprint(bp):
        d = lib.get_data(h)
        o = lib.get_object_for_blueprint(d, bp)
        nm = str(lib.get_variable_name(d))
        if o is not None and nm not in found:
            found[nm] = (h, o)
    return found

def save(asset):
    if not eal.save_loaded_asset(asset, False):
        raise Abort("could not save " + asset.get_path_name())

def boxes_of(mesh):
    out = []
    for b in mesh.get_editor_property("body_setup").get_editor_property("agg_geom").get_editor_property("box_elems"):
        c = b.get_editor_property("center")
        r = b.get_editor_property("rotation")
        out.append(tuple(round(x, 3) for x in (c.x, c.y, c.z, r.pitch, r.yaw, r.roll,
                   b.get_editor_property("x"), b.get_editor_property("y"), b.get_editor_property("z"))))
    return out

# ------------------------------------------------------------------ checks before changing anything
cbp = eal.load_asset(CHAR_BP)
cc = gather(cbp)
cap, cam = cc["CapsuleComponent"][1], cc["Camera"][1]
CAM_Z_OLD = 60.553555
half_now = float(cap.get_unscaled_capsule_half_height())
cam_now = cam.get_editor_property("relative_location")
cam_x, cam_y, cam_z = float(cam_now.x), float(cam_now.y), float(cam_now.z)
print("character now: capsule half height %.2f, camera z %.2f" % (half_now, cam_z))
# A previous run may have changed these in memory without saving; both states are accepted.
if not ((near(half_now, OLD_HALF) and near(cam_z, CAM_Z_OLD)) or (near(half_now, NEW_HALF) and near(cam_z, CAM_Z_OLD - SHORTER))):
    raise Abort("unexpected character capsule / camera")
print("character mesh asset:", cc["Mesh"][1].get_editor_property("skeletal_mesh_asset"))

bbp = eal.load_asset(BOAT_BP)
bc = gather(bbp)
if any(n_.startswith("DeckBarrier") for n_ in bc):
    raise Abort("deck barriers already exist")
pivot = bc["SteeringWheelPivot_1"][1]
pl = pivot.get_editor_property("relative_location")
pl = (float(pl.x), float(pl.y), float(pl.z))
if not (near(pl[0], OLD_PIVOT[0]) and near(pl[1], OLD_PIVOT[1]) and near(pl[2], OLD_PIVOT[2])):
    raise Abort("steering wheel pivot is at %s, expected %s" % (pl, OLD_PIVOT))

hull = eal.load_asset(HULL)
old_boxes = list(hull.get_editor_property("body_setup").get_editor_property("agg_geom").get_editor_property("box_elems"))
old_box_data = boxes_of(hull)
print("hull collision boxes before:", len(old_box_data))
if len(old_box_data) != 207:
    raise Abort("SM_Hull should have 207 collision boxes")
_b = hull.get_bounding_box()
HB0 = (float(_b.min.x), float(_b.min.y), float(_b.min.z), float(_b.max.x), float(_b.max.y), float(_b.max.z))

d = hull.get_static_mesh_description(0)
n = d.get_polygon_count()
pos, polys = {}, {}
i = 0
seen = 0
while seen < n and i < n * 4 + 1000:
    p = unreal.PolygonID(i)
    if d.is_polygon_valid(p):
        vs = d.get_polygon_vertices(p)
        polys[i] = [v.id_value for v in vs]
        for v in vs:
            if v.id_value not in pos:
                pos[v.id_value] = d.get_vertex_position(v)
        seen += 1
    i += 1
if seen != n:
    raise Abort("could not read all hull polygons")
parent = {}
def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a
for ids in polys.values():
    for k in ids[1:]:
        a, b = find(ids[0]), find(k)
        if a != b:
            parent[a] = b
comps = {}
for ids in polys.values():
    comps.setdefault(find(ids[0]), set()).update(ids)
def inside(q):
    return abs(q.x) < 35.0 and 390.0 < q.y < 460.0 and -15.0 < q.z < 130.0
ped = set()
ncomp = 0
for vset in comps.values():
    if all(inside(pos[k]) for k in vset):
        ped |= vset
        ncomp += 1
print("hull: %d polygons, %d vertices, %d separate parts" % (n, len(pos), len(comps)))
if not ped:
    raise Abort("the pedestal is not a separate part of SM_Hull")
P = [pos[k] for k in ped]
bx = (min(q.x for q in P), max(q.x for q in P), min(q.y for q in P), max(q.y for q in P), min(q.z for q in P), max(q.z for q in P))
print("pedestal: %d part(s), %d vertices, x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f" % ((ncomp, len(ped)) + bx))
if not (bx[0] > -30 and bx[1] < 30 and 395 < bx[2] < 405 and 445 < bx[3] < 455 and bx[5] > 100):
    raise Abort("the part found does not look like the pedestal")

# ------------------------------------------------------------------ 1) character
cap.set_editor_property("capsule_half_height", NEW_HALF)
cam.set_editor_property("relative_location", unreal.Vector(cam_x, cam_y, CAM_Z_OLD - SHORTER))
unreal.BlueprintEditorLibrary.compile_blueprint(cbp)
cc = gather(cbp)
if not near(cc["CapsuleComponent"][1].get_unscaled_capsule_half_height(), NEW_HALF):
    raise Abort("capsule height did not change")
if not near(cc["Camera"][1].get_editor_property("relative_location").z, CAM_Z_OLD - SHORTER):
    raise Abort("camera did not move")
save(cbp)
print("character: capsule half height %.1f -> %.1f (height %.0f -> %.0f cm), camera z %.2f -> %.2f" % (
    OLD_HALF, NEW_HALF, 2 * OLD_HALF, 2 * NEW_HALF, CAM_Z_OLD, cc["Camera"][1].get_editor_property("relative_location").z))

# ------------------------------------------------------------------ 2) pedestal and wheel
for k in ped:
    v = unreal.VertexID(k)
    q = d.get_vertex_position(v)
    d.set_vertex_position(v, unreal.Vector(float(q.x), float(q.y) + WHEEL_SHIFT, float(q.z)))
hull.build_from_static_mesh_descriptions([d], False, False)
if boxes_of(hull) != old_box_data:
    print("collision changed by the rebuild (%d boxes); putting the 207 boxes back" % len(boxes_of(hull)))
    body = hull.get_editor_property("body_setup")
    agg = body.get_editor_property("agg_geom")
    agg.set_editor_property("box_elems", old_boxes)
    body.set_editor_property("agg_geom", agg)
    hull.set_editor_property("customized_collision", True)
    hull.modify()
if boxes_of(hull) != old_box_data or sms.get_simple_collision_count(hull) != 207:
    raise Abort("hull collision is not the same as before")
hb = hull.get_bounding_box()
HB = (float(hb.min.x), float(hb.min.y), float(hb.min.z), float(hb.max.x), float(hb.max.y), float(hb.max.z))
print("hull bounds before (%.1f %.1f %.1f)-(%.1f %.1f %.1f) after (%.1f %.1f %.1f)-(%.1f %.1f %.1f)" % (HB0 + HB))
if not all(near(a, b, 0.5) for a, b in zip(HB0, HB)):
    raise Abort("hull bounds changed")
d2 = hull.get_static_mesh_description(0)
moved = [d2.get_vertex_position(unreal.VertexID(k)) for k in ped]
print("pedestal now y %.1f..%.1f" % (min(q.y for q in moved), max(q.y for q in moved)))
if not near(min(q.y for q in moved), bx[2] + WHEEL_SHIFT, 0.1):
    raise Abort("pedestal did not move")
save(hull)
print("SM_Hull saved, 207 collision boxes kept")

pivot.set_editor_property("relative_location", unreal.Vector(OLD_PIVOT[0], OLD_PIVOT[1] + WHEEL_SHIFT, OLD_PIVOT[2]))
print("steering wheel pivot ->", pivot.get_editor_property("relative_location"))

# ------------------------------------------------------------------ 3) deck barriers
def add_box(name, w):
    params = unreal.AddNewSubobjectParams(parent_handle=bc["BoatMesh"][0], new_class=unreal.BoxComponent, blueprint_context=bbp)
    result = sub.add_new_subobject(params)
    handle, fail = (result if isinstance(result, tuple) else (result, ""))
    if not lib.is_handle_valid(handle):
        raise Abort("could not add " + name + ": " + str(fail))
    if not sub.rename_subobject(handle, unreal.Text(name)):
        raise Abort("could not rename " + name)
    o = lib.get_object_for_blueprint(lib.get_data(handle), bbp)
    o.set_editor_property("relative_location", unreal.Vector(w[0], w[1], w[2]))
    o.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=w[6]))
    o.set_editor_property("relative_scale3d", unreal.Vector(1, 1, 1))
    o.set_editor_property("box_extent", unreal.Vector(w[3], w[4], w[5]))
    o.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    o.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
    o.set_collision_object_type(unreal.CollisionChannel.ECC_WORLD_DYNAMIC)
    o.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
    o.set_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN, unreal.CollisionResponseType.ECR_BLOCK)
    o.set_editor_property("can_character_step_up_on", unreal.CanBeCharacterBase.ECB_NO)
    o.set_editor_property("generate_overlap_events", False)
    o.set_editor_property("hidden_in_game", True)
    o.set_editor_property("cast_shadow", False)

for idx, w in enumerate(WALLS):
    add_box("DeckBarrier_%02d" % (idx + 1), w)
unreal.BlueprintEditorLibrary.compile_blueprint(bbp)
save(bbp)
print("BP_SailingBoat_v2: %d deck barriers added, wheel moved; compiled and saved" % len(WALLS))

# ------------------------------------------------------------------ the level
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
boats = [a for a in eas.get_all_level_actors() if a.get_class().get_path_name() == BOAT_BP + ".BP_SailingBoat_v2_C"]
if len(boats) != 1:
    raise Abort("expected one boat in the level")
boat = boats[0]
comps_ = {c.get_name(): c for c in boat.get_components_by_class(unreal.SceneComponent)}
bars = [c for n_, c in sorted(comps_.items()) if n_.startswith("DeckBarrier")]
wp = comps_["SteeringWheelPivot_1"].get_editor_property("relative_location")
print("level boat: %d barriers, wheel pivot (%.2f, %.2f, %.2f)" % (len(bars), wp.x, wp.y, wp.z))
if len(bars) != len(WALLS) or not near(wp.y, OLD_PIVOT[1] + WHEEL_SHIFT):
    raise Abort("the boat in the level did not pick up the changes")
b0 = bars[0]
print("barrier collision: enabled %s | pawn %s | visibility %s | camera %s | world dynamic %s | hidden in game %s" % (
    b0.get_collision_enabled(), b0.get_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN),
    b0.get_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY), b0.get_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA),
    b0.get_collision_response_to_channel(unreal.CollisionChannel.ECC_WORLD_DYNAMIC), b0.get_editor_property("hidden_in_game")))
for b in bars:
    if (b.get_collision_enabled() != unreal.CollisionEnabled.QUERY_ONLY or
            b.get_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN) != unreal.CollisionResponseType.ECR_BLOCK or
            b.get_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY) != unreal.CollisionResponseType.ECR_IGNORE or
            b.get_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA) != unreal.CollisionResponseType.ECR_IGNORE):
        raise Abort(b.get_name() + " has wrong collision settings")
for a in eas.get_all_level_actors():
    if isinstance(a, unreal.PlayerStart):
        l = a.get_actor_location()
        lx, ly, lz = float(l.x), float(l.y), float(l.z)
        if not near(lz, 2046.0, 0.5):
            raise Abort("PlayerStart z is %.1f, expected 2046" % lz)
        a.set_actor_location(unreal.Vector(lx, ly, lz - (OLD_HALF - NEW_HALF)), False, False)
        print("PlayerStart z %.1f -> %.1f" % (lz, a.get_actor_location().z))
if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level():
    raise Abort("could not save the level")
print("level saved. ALL DONE")
