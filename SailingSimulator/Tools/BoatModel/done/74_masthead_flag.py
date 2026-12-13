# Masthead wind flag with the flaga_PG_2 picture.
#  1. flaga_PG_2 texture: normal colour compression, mipmaps (stretched to power of two so it stays sharp far away), clamped edges.
#  2. M_Flag: lit material showing the picture.
#  3. SM_Flag: 90 x 60 cm flag (3:2 like the picture), front and back face, hoist edge at x = 0, picture upright on the front (+Y).
#  4. BP_SailingBoat_v2: FlagStaff (75 cm, 2.5 cm, aluminium) on top of the mast; WindFlagPivot moved to the top of the staff;
#     WindFlagMesh uses SM_Flag. The code keeps turning the pivot into the apparent wind (it streams, flutters and hangs in a calm).
#  5. Material slot names of the boat meshes renamed like the materials (job 71 left them unchanged).
import unreal

FOLDER = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull"
TEX = "/Game/Movement/SailingBoatMovement/flaga_PG_2"
BOAT_BP = "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2"
W, H = 90.0, 60.0                # flag size, cm
MAST_TOP = 1875.5                # top of the mast in boat space
MAST_XY = (0.0, -189.256)
STAFF_LEN = 75.0
STAFF_TOP = MAST_TOP + STAFF_LEN
PIVOT_Z = STAFF_TOP - 2.0 - H / 2.0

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

for p in (FOLDER + "/M_Flag", FOLDER + "/SM_Flag"):
    if eal.does_asset_exist(p):
        raise Abort(p + " already exists")

# ---------------------------------------------------------------- 1. texture
tex = eal.load_asset(TEX)
tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
tex.set_editor_property("srgb", True)
tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
try:
    tex.set_editor_property("power_of_two_mode", unreal.TexturePowerOfTwoSetting.STRETCH_TO_POWER_OF_TWO)
    print("texture: stretched to power of two for mipmaps")
except Exception as e:
    print("texture: power-of-two stretch not available (%s); mipmaps depend on the picture size" % str(e)[:80])
save(tex)
print("texture saved: compression %s, mips %s" % (tex.get_editor_property("compression_settings"), tex.get_editor_property("mip_gen_settings")))

# ---------------------------------------------------------------- 2. material
mat = tools.create_asset("M_Flag", FOLDER, unreal.Material, unreal.MaterialFactoryNew())
ts = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -500, 0)
ts.set_editor_property("parameter_name", "FlagTexture")
ts.set_editor_property("texture", tex)
ro = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 250)
ro.set_editor_property("r", 0.85)
sp = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 350)
sp.set_editor_property("r", 0.3)
ok = [mel.connect_material_property(ts, "RGB", unreal.MaterialProperty.MP_BASE_COLOR),
      mel.connect_material_property(ro, "", unreal.MaterialProperty.MP_ROUGHNESS),
      mel.connect_material_property(sp, "", unreal.MaterialProperty.MP_SPECULAR)]
if not all(ok):
    raise Abort("M_Flag: could not connect %s" % ok)
mel.recompile_material(mat)
save(mat)
print("M_Flag created")

# ---------------------------------------------------------------- 3. flag mesh
sm = tools.create_asset("SM_Flag", FOLDER, unreal.StaticMesh, None)
if not sm:
    raise Abort("could not create SM_Flag")
d = unreal.StaticMesh.create_static_mesh_description(sm)
pg = d.create_polygon_group()
d.set_polygon_group_material_slot_name(pg, "Flag")
T = 0.15  # half thickness, cm
corners = {"TL": (0.0, H / 2), "TR": (W, H / 2), "BR": (W, -H / 2), "BL": (0.0, -H / 2)}
def face(y, order):
    vis = []
    for key in order:
        x, z = corners[key]
        v = d.create_vertex()
        d.set_vertex_position(v, unreal.Vector(x, y, z))
        vi = d.create_vertex_instance(v)
        d.set_vertex_instance_uv(vi, unreal.Vector2D(x / W, (H / 2 - z) / H), 0)
        vis.append(vi)
    r = d.create_polygon(pg, vis)
    return r
face(+T, ["TL", "BL", "BR", "TR"])   # front, faces +Y
face(-T, ["TL", "TR", "BR", "BL"])   # back, faces -Y
print("flag mesh: polygons %d, vertices %d" % (d.get_polygon_count(), d.get_vertex_count()))
sm.build_from_static_mesh_descriptions([d], False, False)
sm.set_editor_property("static_materials", [unreal.StaticMaterial(material_interface=mat, material_slot_name="Flag")])
bs = ses.get_lod_build_settings(sm, 0)
bs.set_editor_property("recompute_normals", True)
bs.set_editor_property("recompute_tangents", True)
ses.set_lod_build_settings(sm, 0, bs)
b = sm.get_bounding_box()
print("SM_Flag bounds (%.1f %.1f %.1f)-(%.1f %.1f %.1f), sections %d" % (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z, sm.get_num_sections(0)))
if not (abs(b.max.x - W) < 0.1 and abs(b.max.z - H / 2) < 0.1 and abs(b.min.z + H / 2) < 0.1 and sm.get_num_sections(0) == 1):
    raise Abort("SM_Flag has the wrong shape")
save(sm)

# ---------------------------------------------------------------- 4. Blueprint
bp = eal.load_asset(BOAT_BP)
def gather():
    found = {}
    for h in sub.k2_gather_subobject_data_for_blueprint(bp):
        dd = lib.get_data(h)
        nm = str(lib.get_variable_name(dd))
        if nm not in found:
            found[nm] = (h, lib.get_object_for_blueprint(dd, bp))
    return found
c = gather()
if "FlagStaff" in c:
    raise Abort("FlagStaff already exists")
pivot, flag = c["WindFlagPivot"][1], c["WindFlagMesh"][1]
pivot.set_editor_property("relative_location", unreal.Vector(MAST_XY[0], MAST_XY[1], PIVOT_Z))
flag.set_editor_property("static_mesh", sm)
flag.set_editor_property("override_materials", [])
flag.set_editor_property("relative_location", unreal.Vector(1.5, 0.0, 0.0))
flag.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))
flag.set_editor_property("relative_scale3d", unreal.Vector(1.0, 1.0, 1.0))
flag.set_editor_property("cast_shadow", True)

params = unreal.AddNewSubobjectParams(parent_handle=c["BoatMesh"][0], new_class=unreal.StaticMeshComponent, blueprint_context=bp)
res = sub.add_new_subobject(params)
handle, fail = (res if isinstance(res, tuple) else (res, ""))
if not lib.is_handle_valid(handle) or not sub.rename_subobject(handle, unreal.Text("FlagStaff")):
    raise Abort("could not add FlagStaff: %s" % fail)
staff = lib.get_object_for_blueprint(lib.get_data(handle), bp)
staff.set_editor_property("static_mesh", unreal.load_asset("/Engine/BasicShapes/Cylinder"))
staff.set_editor_property("relative_location", unreal.Vector(MAST_XY[0], MAST_XY[1], MAST_TOP + STAFF_LEN / 2))
staff.set_editor_property("relative_scale3d", unreal.Vector(0.025, 0.025, STAFF_LEN / 100.0))
staff.set_editor_property("override_materials", [eal.load_asset(FOLDER + "/Mast_and_boom")])
staff.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
staff.set_collision_profile_name("NoCollision")
staff.set_editor_property("can_character_step_up_on", unreal.CanBeCharacterBase.ECB_NO)
staff.set_editor_property("generate_overlap_events", False)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
save(bp)
print("Blueprint: flag pivot at (%.1f, %.1f, %.1f), FlagStaff %.1f..%.1f; saved" % (MAST_XY[0], MAST_XY[1], PIVOT_Z, MAST_TOP, STAFF_TOP))

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
boats = [a for a in eas.get_all_level_actors() if a.get_class().get_path_name() == BOAT_BP + ".BP_SailingBoat_v2_C"]
comps = {x.get_name(): x for x in boats[0].get_components_by_class(unreal.SceneComponent)}
pl = comps["WindFlagPivot"].get_editor_property("relative_location")
print("level boat: flag pivot (%.1f, %.1f, %.1f), flag mesh %s, staff %s" % (pl.x, pl.y, pl.z, comps["WindFlagMesh"].get_editor_property("static_mesh").get_name(), "FlagStaff" in comps))
if abs(pl.z - PIVOT_Z) > 0.1 or "FlagStaff" not in comps:
    raise Abort("the boat in the level did not pick up the changes")
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()

# ---------------------------------------------------------------- 5. slot names
SLOTS = {"Material_026": "Hull_and_deck", "Material_027": "Cockpit_seats", "Material_028": "Windows_and_hatch", "Material_029": "Keel",
         "Material_030": "Lifelines_and_rudder", "Material_031": "Bowsprit", "Material_032": "Wheel_pedestal", "Material_033": "Cabin_top_fitting",
         "Material_034": "Pulpits_and_stanchions", "Material_035": "Jib", "Material_036": "Wheel_hub", "Material_037": "Wheel_spokes",
         "Material_038": "Wheel_rim", "Material_039": "Mast_and_boom", "Material_040": "Mainsail"}
for m in ("SM_Hull", "SM_Wheel", "SM_MastOnly", "SM_Boom", "SM_MainSail", "SM_Mast"):
    mesh = eal.load_asset(FOLDER + "/" + m)
    secs = [ses.get_lod_material_slot(mesh, 0, i) for i in range(mesh.get_num_sections(0))]
    mats = [s.get_editor_property("material_interface") for s in mesh.get_editor_property("static_materials")]
    new_list = []
    for s in mesh.get_editor_property("static_materials"):
        nm = str(s.get_editor_property("material_slot_name"))
        if nm in SLOTS:
            s.set_editor_property("material_slot_name", SLOTS[nm])
        new_list.append(s)
    mesh.set_editor_property("static_materials", new_list)
    names = [str(s.get_editor_property("material_slot_name")) for s in mesh.get_editor_property("static_materials")]
    if [s.get_editor_property("material_interface") for s in mesh.get_editor_property("static_materials")] != mats or \
       [ses.get_lod_material_slot(mesh, 0, i) for i in range(mesh.get_num_sections(0))] != secs:
        raise Abort(m + ": materials changed while renaming slots")
    save(mesh)
    print("%-12s slots %s" % (m, names))
print("ALL DONE")
