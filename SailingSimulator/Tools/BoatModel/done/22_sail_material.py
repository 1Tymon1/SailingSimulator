# SM_MainSail was cut from a copy of the mast model and its only section uses slot 0 (the mast / boom material).
# Points it to slot 1, the sail material of the model, and checks SM_Boom and SM_MastOnly.
import unreal

FOLDER = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull"
ses = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
eal = unreal.EditorAssetLibrary

def slots(sm):
    return [(str(m.get_editor_property("material_slot_name")),
             m.get_editor_property("material_interface").get_name() if m.get_editor_property("material_interface") else None)
            for m in sm.get_editor_property("static_materials")]

sail = eal.load_asset(FOLDER + "/SM_MainSail")
orig = eal.load_asset(FOLDER + "/SM_Mast")
print("SM_Mast slots", slots(orig), "sections", ses.get_number_materials(orig) if hasattr(ses, "get_number_materials") else "?")
for i in range(2):
    try:
        print("SM_Mast section %d -> slot %s" % (i, ses.get_lod_material_slot(orig, 0, i)))
    except Exception as e:
        print("SM_Mast section %d: %s" % (i, str(e)[:80]))
print("SM_MainSail slots", slots(sail))
s = slots(sail)
if len(s) != 2 or s[1][1] is None:
    raise RuntimeError("SM_MainSail has unexpected material slots")
ses.set_lod_material_slot(sail, 1, 0, 0)
print("SM_MainSail section 0 -> slot", ses.get_lod_material_slot(sail, 0, 0))
if ses.get_lod_material_slot(sail, 0, 0) != 1:
    raise RuntimeError("could not change the slot")
if not eal.save_loaded_asset(sail, False):
    raise RuntimeError("could not save SM_MainSail")
for n in ("SM_Boom", "SM_MastOnly"):
    sm = eal.load_asset(FOLDER + "/" + n)
    print(n, "section 0 -> slot", ses.get_lod_material_slot(sm, 0, 0), slots(sm))
print("saved")
