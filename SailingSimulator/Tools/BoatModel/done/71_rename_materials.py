# Renames the boat material instances after the parts they colour, removes the redirectors left behind, and gives
# the material slots of the meshes the same names. Only names change: every section keeps its material.
import unreal
FOLDER = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull"
NAMES = {
    "Material_026": "Hull_and_deck",
    "Material_027": "Cockpit_seats",
    "Material_028": "Windows_and_hatch",
    "Material_029": "Keel",
    "Material_030": "Lifelines_and_rudder",
    "Material_031": "Bowsprit",
    "Material_032": "Wheel_pedestal",
    "Material_033": "Cabin_top_fitting",
    "Material_034": "Pulpits_and_stanchions",
    "Material_035": "Jib",
    "Material_036": "Wheel_hub",
    "Material_037": "Wheel_spokes",
    "Material_038": "Wheel_rim",
    "Material_039": "Mast_and_boom",
    "Material_040": "Mainsail",
}
MESHES = ["SM_Hull", "SM_Wheel", "SM_MastOnly", "SM_Boom", "SM_MainSail", "SM_Mast"]
eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
ses = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

class Abort(Exception):
    pass

def snapshot():
    out = {}
    for m in MESHES:
        sm = eal.load_asset(FOLDER + "/" + m)
        mats = [s.get_editor_property("material_interface") for s in sm.get_editor_property("static_materials")]
        secs = [ses.get_lod_material_slot(sm, 0, i) for i in range(sm.get_num_sections(0))]
        out[m] = ([x.get_path_name() if x else None for x in mats], secs)
    return out

for old, new in NAMES.items():
    if not eal.does_asset_exist(FOLDER + "/" + old):
        raise Abort(old + " not found")
    if eal.does_asset_exist(FOLDER + "/" + new):
        raise Abort(new + " already exists")
before = snapshot()

data = [unreal.AssetRenameData(eal.load_asset(FOLDER + "/" + old), FOLDER, new) for old, new in NAMES.items()]
if not tools.rename_assets(data):
    raise Abort("rename failed")
for old, new in NAMES.items():
    if not eal.does_asset_exist(FOLDER + "/" + new):
        raise Abort(new + " missing after the rename")
print("renamed %d materials" % len(NAMES))

ar = unreal.AssetRegistryHelpers.get_asset_registry()
redirs = [a.get_asset() for a in ar.get_assets_by_path(FOLDER, False) if str(a.asset_class_path.asset_name) == "ObjectRedirector"]
print("redirectors left by the rename:", len(redirs))
if redirs:
    try:
        tools.fixup_referencers(redirs, False, unreal.RedirectFixupMode.DELETE_FIXED_UP_REDIRECTORS)
    except TypeError:
        tools.fixup_referencers(redirs)
    left = [a for a in ar.get_assets_by_path(FOLDER, False) if str(a.asset_class_path.asset_name) == "ObjectRedirector"]
    print("redirectors after fix-up:", len(left))

# material slot names of the meshes
slot_names = {old: new for old, new in NAMES.items()}
for m in MESHES:
    sm = eal.load_asset(FOLDER + "/" + m)
    slots = sm.get_editor_property("static_materials")
    changed = False
    for s in slots:
        nm = str(s.get_editor_property("material_slot_name"))
        if nm in slot_names:
            s.set_editor_property("material_slot_name", slot_names[nm])
            changed = True
    if changed:
        sm.set_editor_property("static_materials", slots)
        sm.modify()
    print("%-12s slots: %s" % (m, [str(s.get_editor_property("material_slot_name")) for s in sm.get_editor_property("static_materials")]))

after = snapshot()
for m in MESHES:
    old_paths = [p.replace(".Material_", ".X_") if p else None for p in before[m][0]]
    new_mats = after[m][0]
    # same material objects in the same order: compare by the new names expected
    expected = []
    for p in before[m][0]:
        short = p.split(".")[-1] if p else None
        expected.append(FOLDER + "/" + NAMES[short] + "." + NAMES[short] if short in NAMES else p)
    if new_mats != expected or after[m][1] != before[m][1]:
        raise Abort("%s: materials or section mapping changed: %s / %s" % (m, new_mats, after[m][1]))
for m in MESHES:
    if not eal.save_loaded_asset(eal.load_asset(FOLDER + "/" + m), False):
        raise Abort("could not save " + m)
for new in NAMES.values():
    eal.save_asset(FOLDER + "/" + new, False)
print("all meshes keep the same material on every section; saved. DONE")
