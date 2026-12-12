# After the rebuild: checks that the jib sheet is gone everywhere (class, Blueprint, boat in the level),
# that the new code is loaded, and removes the unused SM_Boom_MainSail.
import unreal

BP_PATH = "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2"
FOLDER = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull"
problems = []

cls = unreal.SailingBoat_v2
cdo_native = unreal.get_default_object(cls)
for prop, expect in (("jib_sheet_handle", False), ("jib_area_m2", False), ("main_sail_area_m2", True), ("boom_response", True), ("max_boom_swing_rate_deg", True)):
    try:
        cdo_native.get_editor_property(prop)
        has = True
    except Exception:
        has = False
    print("class property %-24s present: %s" % (prop, has))
    if has != expect:
        problems.append("class property " + prop)
print("BoatControl values:", [m for m in dir(unreal.BoatControl) if m.isupper()])
if hasattr(unreal.BoatControl, "JIB_SHEET"):
    problems.append("BoatControl still has JIB_SHEET")
print("has get_boom_angle_deg:", hasattr(cdo_native, "get_boom_angle_deg"))

bp = unreal.EditorAssetLibrary.load_asset(BP_PATH)
cdo = unreal.get_default_object(bp.generated_class())
print("Blueprint main_sail_area_m2 = %.1f" % cdo.get_editor_property("main_sail_area_m2"))
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary
names = sorted(set(str(lib.get_variable_name(lib.get_data(h))) for h in sub.k2_gather_subobject_data_for_blueprint(bp)))
print("Blueprint components:", names)
for n in ("Mast", "MainSailPivot", "MainSailBoom", "MainSail", "MainSheetHandle", "WindFlagPivot", "SteeringWheelPivot_1"):
    if n not in names:
        problems.append("Blueprint lacks " + n)
if any("Jib" in n for n in names):
    problems.append("Blueprint still lists a jib component")
stray = unreal.find_object(None, cdo.get_path_name() + ".JibSheetHandle")
print("stray JibSheetHandle on the Blueprint default object:", stray)
if stray is not None:
    problems.append("stray JibSheetHandle object on the Blueprint default object")

actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
boats = [a for a in actors if a.get_class().get_path_name() == BP_PATH + ".BP_SailingBoat_v2_C"]
print("boats in the level:", len(boats))
for b in boats:
    comps = sorted(c.get_name() for c in b.get_components_by_class(unreal.ActorComponent))
    print("level boat components:", comps)
    if any("Jib" in c for c in comps):
        problems.append("the boat in the level still has a jib component")
    s = unreal.find_object(None, b.get_path_name() + ".JibSheetHandle")
    print("stray JibSheetHandle on the level boat:", s)
    if s is not None:
        problems.append("stray JibSheetHandle object on the level boat")

old = FOLDER + "/SM_Boom_MainSail"
if unreal.EditorAssetLibrary.does_asset_exist(old):
    refs = unreal.EditorAssetLibrary.find_package_referencers_for_asset(old, False)
    print("SM_Boom_MainSail referenced by:", list(refs))
    if len(refs) == 0:
        print("SM_Boom_MainSail deleted:", unreal.EditorAssetLibrary.delete_asset(old))

print("PROBLEMS:", problems if problems else "none")
