# Step 2 (second version): imports the model again at real size and puts the new yacht model (SM_Hull, SM_Mast, SM_Wheel) into BP_SailingBoat_v2, keeping everything the old boat did.
# Run in the Unreal Editor:  py "<this file>"   Writes Tools/BoatModel/results/step2.json
# A copy of the Blueprint as it was is kept as BP_SailingBoat_v2_OldModel. The script can be run again safely.
import unreal, os, json, traceback

RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(RESULTS, exist_ok=True)
report = {"steps": [], "errors": [], "warnings": []}

def log(msg):
    report["steps"].append(msg)
    unreal.log("BoatModel step 2: " + msg)

def warn(msg):
    report["warnings"].append(msg)
    unreal.log_warning("BoatModel step 2: " + msg)

def vec(v):
    return [round(v.x, 3), round(v.y, 3), round(v.z, 3)]

class Abort(Exception):
    pass

FOLDER = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull"
BP_PATH = "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2"
BACKUP_PATH = "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2_OldModel"

# All positions below are in the space of BoatMesh (cm), measured from the model: 1 model unit = 1 m = 100 cm,
# Unreal X = model X (starboard), Unreal Y = -model Y (the bow points to -Y, like the old boat), Unreal Z = model Z.
WHEEL_CENTER = unreal.Vector(0.0, 461.91, 80.94)          # hub of the steering wheel
WHEEL_HITBOX_EXTENT = unreal.Vector(48.0, 18.0, 48.0)      # wheel is 86 cm across and 31 cm thick
MAIN_SHEET_HANDLE = unreal.Vector(137.5, 400.0, 97.0)       # starboard cockpit coaming, in front of the wheel
JIB_SHEET_HANDLE = unreal.Vector(-137.5, 400.0, 97.0)       # port cockpit coaming
WIND_FLAG_PIVOT = unreal.Vector(0.0, 600.0, 210.0)          # above the stern pulpit
PLAYER_START_OFFSET = unreal.Vector(0.0, 510.0, 96.0)       # cockpit floor behind the wheel (floor at 5 cm, capsule half height 88)
PLAYER_START_YAW_OFFSET = -90.0                             # looking at the bow (-Y)

# Buoyancy: same radius, coefficient and damping as before. With the physics mass of 400 kg set in SailingBoat_v2.cpp
# each sphere sinks 72.4 cm, which puts the waterline 100 cm below the origin of the hull (1 m under the cockpit floor).
PONTOON_RADIUS = 500.0
PONTOON_Z = 327.6
PONTOONS = [unreal.Vector(0.0, -460.0, PONTOON_Z),    # bow
            unreal.Vector(0.0, 440.0, PONTOON_Z),     # stern
            unreal.Vector(-160.0, -10.0, PONTOON_Z),  # port
            unreal.Vector(160.0, -10.0, PONTOON_Z)]   # starboard

# Expected size of the meshes after scaling (cm), from the FBX.
EXPECTED = {
    "SM_Hull":  ([-226.86, -777.68, -376.64], [226.86, 625.04, 1865.94]),
    "SM_Mast":  ([-8.0, -197.26, 105.30], [84.64, 431.78, 1875.54]),
    "SM_Wheel": ([-43.08, 446.59, 37.86], [43.08, 477.24, 124.02]),
}

# Walkable collision of the hull: boxes [centre x, y, z, size x, y, z] following deck, cockpit, seats and cabin top.
HULL_BOXES = [[0.0, 600.0, -52.5, 325.0, 25.0, 155.0], [-150.0, 575.0, -45.0, 25.0, 25.0, 170.0], [-112.5, 575.0, -42.5, 50.0, 25.0, 175.0], [-75.0, 575.0, -50.0, 25.0, 25.0, 160.0], [-50.0, 575.0, -47.5, 25.0, 25.0, 165.0], [0.0, 575.0, -42.5, 75.0, 25.0, 175.0], [50.0, 575.0, -47.5, 25.0, 25.0, 165.0], [75.0, 575.0, -50.0, 25.0, 25.0, 160.0], [112.5, 575.0, -42.5, 50.0, 25.0, 175.0], [150.0, 575.0, -45.0, 25.0, 25.0, 170.0], [-150.0, 550.0, -42.5, 25.0, 25.0, 175.0], [-112.5, 550.0, -40.0, 50.0, 25.0, 180.0], [-25.0, 550.0, -57.5, 25.0, 25.0, 145.0], [0.0, 550.0, -55.0, 25.0, 25.0, 150.0], [25.0, 550.0, -57.5, 25.0, 25.0, 145.0], [112.5, 550.0, -40.0, 50.0, 25.0, 180.0], [150.0, 550.0, -42.5, 25.0, 25.0, 175.0], [-150.0, 525.0, -40.0, 25.0, 25.0, 180.0], [-125.0, 525.0, -35.0, 25.0, 25.0, 190.0], [-25.0, 525.0, -62.5, 25.0, 25.0, 135.0], [0.0, 525.0, -60.0, 25.0, 25.0, 140.0], [25.0, 525.0, -62.5, 25.0, 25.0, 135.0], [125.0, 525.0, -35.0, 25.0, 25.0, 190.0], [150.0, 525.0, -40.0, 25.0, 25.0, 180.0], [-175.0, 500.0, -45.0, 25.0, 25.0, 170.0], [-150.0, 500.0, -35.0, 25.0, 25.0, 190.0], [-125.0, 500.0, -30.0, 25.0, 25.0, 200.0], [-100.0, 512.5, -37.5, 25.0, 50.0, 185.0], [-62.5, 525.0, -50.0, 50.0, 75.0, 160.0], [-25.0, 500.0, -65.0, 25.0, 25.0, 130.0], [0.0, 500.0, -62.5, 25.0, 25.0, 135.0], [25.0, 500.0, -65.0, 25.0, 25.0, 130.0], [62.5, 525.0, -50.0, 50.0, 75.0, 160.0], [100.0, 512.5, -37.5, 25.0, 50.0, 185.0], [125.0, 500.0, -30.0, 25.0, 25.0, 200.0], [150.0, 500.0, -35.0, 25.0, 25.0, 190.0], [175.0, 500.0, -45.0, 25.0, 25.0, 170.0], [-175.0, 475.0, -42.5, 25.0, 25.0, 175.0], [-137.5, 475.0, -27.5, 50.0, 25.0, 205.0], [-100.0, 475.0, -42.5, 25.0, 25.0, 175.0], [-50.0, 475.0, -52.5, 25.0, 25.0, 155.0], [50.0, 475.0, -52.5, 25.0, 25.0, 155.0], [100.0, 475.0, -42.5, 25.0, 25.0, 175.0], [137.5, 475.0, -27.5, 50.0, 25.0, 205.0], [175.0, 475.0, -42.5, 25.0, 25.0, 175.0], [-175.0, 450.0, -37.5, 25.0, 25.0, 185.0], [-50.0, 450.0, -57.5, 25.0, 25.0, 145.0], [50.0, 450.0, -57.5, 25.0, 25.0, 145.0], [175.0, 450.0, -37.5, 25.0, 25.0, 185.0], [-175.0, 425.0, -35.0, 25.0, 25.0, 190.0], [-100.0, 437.5, -45.0, 25.0, 50.0, 170.0], [100.0, 437.5, -45.0, 25.0, 50.0, 170.0], [175.0, 425.0, -35.0, 25.0, 25.0, 190.0], [-100.0, 400.0, -47.5, 25.0, 25.0, 165.0], [-75.0, 437.5, -50.0, 25.0, 100.0, 160.0], [-50.0, 412.5, -60.0, 25.0, 50.0, 140.0], [50.0, 412.5, -60.0, 25.0, 50.0, 140.0], [75.0, 437.5, -50.0, 25.0, 100.0, 160.0], [100.0, 400.0, -47.5, 25.0, 25.0, 165.0], [-175.0, 387.5, -32.5, 25.0, 50.0, 195.0], [-137.5, 412.5, -25.0, 50.0, 100.0, 210.0], [-50.0, 375.0, -62.5, 25.0, 25.0, 135.0], [0.0, 425.0, -65.0, 75.0, 125.0, 130.0], [50.0, 375.0, -62.5, 25.0, 25.0, 135.0], [137.5, 412.5, -25.0, 50.0, 100.0, 210.0], [175.0, 387.5, -32.5, 25.0, 50.0, 195.0], [-150.0, 350.0, -22.5, 25.0, 25.0, 215.0], [-125.0, 350.0, -25.0, 25.0, 25.0, 210.0], [125.0, 350.0, -25.0, 25.0, 25.0, 210.0], [150.0, 350.0, -22.5, 25.0, 25.0, 215.0], [-200.0, 337.5, -42.5, 25.0, 50.0, 175.0], [-175.0, 337.5, -30.0, 25.0, 50.0, 200.0], [-137.5, 325.0, -25.0, 50.0, 25.0, 210.0], [137.5, 325.0, -25.0, 50.0, 25.0, 210.0], [175.0, 337.5, -30.0, 25.0, 50.0, 200.0], [200.0, 337.5, -42.5, 25.0, 50.0, 175.0], [-200.0, 300.0, -40.0, 25.0, 25.0, 180.0], [-175.0, 300.0, -27.5, 25.0, 25.0, 205.0], [-150.0, 300.0, -25.0, 25.0, 25.0, 210.0], [-125.0, 300.0, -27.5, 25.0, 25.0, 205.0], [125.0, 300.0, -27.5, 25.0, 25.0, 205.0], [150.0, 300.0, -25.0, 25.0, 25.0, 210.0], [175.0, 300.0, -27.5, 25.0, 25.0, 205.0], [200.0, 300.0, -40.0, 25.0, 25.0, 180.0], [-175.0, 275.0, -25.0, 25.0, 25.0, 210.0], [-150.0, 275.0, -27.5, 25.0, 25.0, 205.0], [-125.0, 275.0, -30.0, 25.0, 25.0, 200.0], [125.0, 275.0, -30.0, 25.0, 25.0, 200.0], [150.0, 275.0, -27.5, 25.0, 25.0, 205.0], [175.0, 275.0, -25.0, 25.0, 25.0, 210.0], [-162.5, 250.0, -27.5, 50.0, 25.0, 205.0], [-125.0, 250.0, -32.5, 25.0, 25.0, 195.0], [-87.5, 312.5, -50.0, 50.0, 150.0, 160.0], [0.0, 300.0, -65.0, 125.0, 125.0, 130.0], [87.5, 312.5, -50.0, 50.0, 150.0, 160.0], [125.0, 250.0, -32.5, 25.0, 25.0, 195.0], [162.5, 250.0, -27.5, 50.0, 25.0, 205.0], [-200.0, 250.0, -37.5, 25.0, 75.0, 185.0], [-175.0, 225.0, -32.5, 25.0, 25.0, 195.0], [0.0, 225.0, -10.0, 275.0, 25.0, 240.0], [175.0, 225.0, -32.5, 25.0, 25.0, 195.0], [200.0, 250.0, -37.5, 25.0, 75.0, 185.0], [-200.0, 200.0, -40.0, 25.0, 25.0, 180.0], [-175.0, 200.0, -35.0, 25.0, 25.0, 190.0], [-150.0, 212.5, -27.5, 25.0, 50.0, 205.0], [-75.0, 200.0, -7.5, 125.0, 25.0, 245.0], [0.0, 200.0, -5.0, 25.0, 25.0, 250.0], [75.0, 200.0, -7.5, 125.0, 25.0, 245.0], [150.0, 212.5, -27.5, 25.0, 50.0, 205.0], [175.0, 200.0, -35.0, 25.0, 25.0, 190.0], [200.0, 200.0, -40.0, 25.0, 25.0, 180.0], [-200.0, 175.0, -42.5, 25.0, 25.0, 175.0], [-175.0, 175.0, -37.5, 25.0, 25.0, 185.0], [0.0, 175.0, -7.5, 275.0, 25.0, 245.0], [175.0, 175.0, -37.5, 25.0, 25.0, 185.0], [200.0, 175.0, -42.5, 25.0, 25.0, 175.0], [-187.5, 150.0, -42.5, 50.0, 25.0, 175.0], [187.5, 150.0, -42.5, 50.0, 25.0, 175.0], [0.0, 137.5, -5.0, 275.0, 50.0, 250.0], [0.0, 87.5, -2.5, 275.0, 50.0, 255.0], [-187.5, 87.5, -45.0, 50.0, 100.0, 170.0], [187.5, 87.5, -45.0, 50.0, 100.0, 170.0], [-150.0, 100.0, -25.0, 25.0, 175.0, 210.0], [150.0, 100.0, -25.0, 25.0, 175.0, 210.0], [-150.0, -0.0, -27.5, 25.0, 25.0, 205.0], [0.0, 25.0, 0.0, 275.0, 75.0, 260.0], [150.0, -0.0, -27.5, 25.0, 25.0, 205.0], [-125.0, -25.0, -2.5, 25.0, 25.0, 255.0], [0.0, -25.0, 0.0, 225.0, 25.0, 260.0], [125.0, -25.0, -2.5, 25.0, 25.0, 255.0], [-150.0, -37.5, -30.0, 25.0, 50.0, 200.0], [0.0, -50.0, -2.5, 275.0, 25.0, 255.0], [150.0, -37.5, -30.0, 25.0, 50.0, 200.0], [-187.5, -25.0, -42.5, 50.0, 125.0, 175.0], [-125.0, -75.0, -5.0, 25.0, 25.0, 250.0], [125.0, -75.0, -5.0, 25.0, 25.0, 250.0], [187.5, -25.0, -42.5, 50.0, 125.0, 175.0], [-187.5, -100.0, -40.0, 50.0, 25.0, 180.0], [-150.0, -87.5, -32.5, 25.0, 50.0, 195.0], [-125.0, -100.0, -7.5, 25.0, 25.0, 245.0], [125.0, -100.0, -7.5, 25.0, 25.0, 245.0], [150.0, -87.5, -32.5, 25.0, 50.0, 195.0], [187.5, -100.0, -40.0, 50.0, 25.0, 180.0], [-150.0, -125.0, -35.0, 25.0, 25.0, 190.0], [-125.0, -125.0, -10.0, 25.0, 25.0, 240.0], [0.0, -100.0, -2.5, 225.0, 75.0, 255.0], [125.0, -125.0, -10.0, 25.0, 25.0, 240.0], [150.0, -125.0, -35.0, 25.0, 25.0, 190.0], [-175.0, -137.5, -40.0, 25.0, 50.0, 180.0], [-150.0, -150.0, -37.5, 25.0, 25.0, 185.0], [-125.0, -150.0, -12.5, 25.0, 25.0, 235.0], [125.0, -150.0, -12.5, 25.0, 25.0, 235.0], [150.0, -150.0, -37.5, 25.0, 25.0, 185.0], [175.0, -137.5, -40.0, 25.0, 50.0, 180.0], [-125.0, -175.0, -17.5, 25.0, 25.0, 225.0], [0.0, -162.5, -5.0, 225.0, 50.0, 250.0], [125.0, -175.0, -17.5, 25.0, 25.0, 225.0], [-125.0, -200.0, -20.0, 25.0, 25.0, 220.0], [125.0, -200.0, -20.0, 25.0, 25.0, 220.0], [-162.5, -200.0, -40.0, 50.0, 75.0, 180.0], [-125.0, -225.0, -22.5, 25.0, 25.0, 215.0], [0.0, -212.5, -7.5, 225.0, 50.0, 245.0], [125.0, -225.0, -22.5, 25.0, 25.0, 215.0], [162.5, -200.0, -40.0, 50.0, 75.0, 180.0], [-150.0, -250.0, -37.5, 25.0, 25.0, 185.0], [-125.0, -250.0, -25.0, 25.0, 25.0, 210.0], [0.0, -250.0, -10.0, 225.0, 25.0, 240.0], [125.0, -250.0, -25.0, 25.0, 25.0, 210.0], [150.0, -250.0, -37.5, 25.0, 25.0, 185.0], [-125.0, -275.0, -30.0, 25.0, 25.0, 200.0], [0.0, -275.0, -12.5, 225.0, 25.0, 235.0], [125.0, -275.0, -30.0, 25.0, 25.0, 200.0], [-150.0, -287.5, -35.0, 25.0, 50.0, 190.0], [-125.0, -300.0, -32.5, 25.0, 25.0, 195.0], [-100.0, -300.0, -15.0, 25.0, 25.0, 230.0], [0.0, -300.0, -12.5, 175.0, 25.0, 235.0], [100.0, -300.0, -15.0, 25.0, 25.0, 230.0], [125.0, -300.0, -32.5, 25.0, 25.0, 195.0], [150.0, -287.5, -35.0, 25.0, 50.0, 190.0], [-137.5, -325.0, -32.5, 50.0, 25.0, 195.0], [-100.0, -325.0, -20.0, 25.0, 25.0, 220.0], [0.0, -325.0, -15.0, 175.0, 25.0, 230.0], [100.0, -325.0, -20.0, 25.0, 25.0, 220.0], [137.5, -325.0, -32.5, 50.0, 25.0, 195.0], [-125.0, -350.0, -32.5, 25.0, 25.0, 195.0], [-100.0, -350.0, -22.5, 25.0, 25.0, 215.0], [0.0, -350.0, -17.5, 175.0, 25.0, 225.0], [100.0, -350.0, -22.5, 25.0, 25.0, 215.0], [125.0, -350.0, -32.5, 25.0, 25.0, 195.0], [-125.0, -375.0, -30.0, 25.0, 25.0, 200.0], [-100.0, -375.0, -27.5, 25.0, 25.0, 205.0], [0.0, -375.0, -20.0, 175.0, 25.0, 220.0], [100.0, -375.0, -27.5, 25.0, 25.0, 205.0], [125.0, -375.0, -30.0, 25.0, 25.0, 200.0], [-112.5, -400.0, -30.0, 50.0, 25.0, 200.0], [-75.0, -400.0, -25.0, 25.0, 25.0, 210.0], [0.0, -400.0, -22.5, 125.0, 25.0, 215.0], [75.0, -400.0, -25.0, 25.0, 25.0, 210.0], [112.5, -400.0, -30.0, 50.0, 25.0, 200.0], [-100.0, -425.0, -30.0, 25.0, 25.0, 200.0], [0.0, -425.0, -27.5, 175.0, 25.0, 205.0], [100.0, -425.0, -30.0, 25.0, 25.0, 200.0], [0.0, -462.5, -27.5, 225.0, 50.0, 205.0], [0.0, -512.5, -27.5, 175.0, 50.0, 205.0], [0.0, -562.5, -27.5, 125.0, 50.0, 205.0], [0.0, -612.5, -27.5, 75.0, 50.0, 205.0], [0.0, -662.5, -27.5, 25.0, 50.0, 205.0]]

def bbox_close(mesh, name, scale):
    b = mesh.get_bounding_box()
    lo, hi = EXPECTED[name]
    got = vec(b.min) + vec(b.max)
    want = [v * scale for v in lo + hi]
    tol = max(1.0, 0.002 * max(abs(v) for v in want))
    return all(abs(g - w) <= tol for g, w in zip(got, want)), got

def save(asset):
    if not unreal.EditorAssetLibrary.save_loaded_asset(asset, False):
        raise Abort("could not save " + asset.get_path_name())

try:
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

    # ------------------------------------------------------------------ 0. import the FBX again at real size, without Nanite and collision
    # (changing the build scale of the first import did not change the size of the mesh, so the size is fixed at import)
    fbx = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()),
                       "Movement", "SailingBoatMovement", "New_boat_2", "Sailboat_hull", "sailing_hull.fbx")
    if not os.path.isfile(fbx):
        raise Abort("FBX not found: " + fbx)
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", False)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    ui.set_editor_property("import_materials", True)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("import_animations", False)
    smd = ui.get_editor_property("static_mesh_import_data")
    smd.set_editor_property("import_uniform_scale", 0.001)
    smd.set_editor_property("combine_meshes", False)
    smd.set_editor_property("auto_generate_collision", False)
    smd.set_editor_property("build_nanite", False)
    smd.set_editor_property("convert_scene", True)
    smd.set_editor_property("convert_scene_unit", True)
    smd.set_editor_property("force_front_x_axis", False)
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", fbx)
    task.set_editor_property("destination_path", FOLDER)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", False)
    task.set_editor_property("async_", False)
    task.set_editor_property("options", ui)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    report["reimported"] = [str(p) for p in task.get_editor_property("imported_object_paths")]
    log("FBX imported again at 1/1000 scale: " + ", ".join(p.split(".")[-1] for p in report["reimported"]))

    meshes = {}
    for name in EXPECTED:
        m = unreal.EditorAssetLibrary.load_asset(FOLDER + "/" + name)
        if not isinstance(m, unreal.StaticMesh):
            raise Abort(name + " not found in " + FOLDER + " (run step 1 first)")
        meshes[name] = m

    bp = unreal.EditorAssetLibrary.load_asset(BP_PATH)
    if not bp:
        raise Abort("BP_SailingBoat_v2 not found")

    # ------------------------------------------------------------------ 1. backup of the Blueprint
    if unreal.EditorAssetLibrary.does_asset_exist(BACKUP_PATH):
        log("backup already exists: " + BACKUP_PATH)
    else:
        dup = unreal.EditorAssetLibrary.duplicate_asset(BP_PATH, BACKUP_PATH)
        if not dup:
            raise Abort("could not make the backup copy " + BACKUP_PATH)
        save(dup)
        log("backup saved: " + BACKUP_PATH)

    # ------------------------------------------------------------------ 2. meshes: real size, no Nanite, collision
    for name, m in meshes.items():
        settings = sms.get_lod_build_settings(m, 0)
        scale_before = vec(settings.get_editor_property("build_scale3d"))
        report.setdefault("build_scale_after_import", {})[name] = scale_before
        if scale_before != [1.0, 1.0, 1.0]:
            # the import keeps build settings of an existing asset; the earlier 0.001 must not be applied twice
            settings.set_editor_property("build_scale3d", unreal.Vector(1.0, 1.0, 1.0))
            sms.set_lod_build_settings(m, 0, settings)
            log(name + ": build scale reset to 1 (was %s)" % scale_before)
        ok_real, got = bbox_close(m, name, 1.0)
        report.setdefault("mesh_bounds", {})[name] = got
        if not ok_real:
            raise Abort(name + " does not have the expected real size after import: " + str(got))
        log(name + ": real size confirmed")

        nanite = sms.get_nanite_settings(m)
        if nanite.get_editor_property("enabled"):
            nanite.set_editor_property("enabled", False)
            sms.set_nanite_settings(m, nanite, True)
            log(name + ": Nanite off (the VR renderer of this project does not use Nanite)")

        if sms.get_simple_collision_count(m) > 0 or sms.get_convex_collision_count(m) > 0:
            sms.remove_collisions_with_notification(m, True)
            log(name + ": generated collision removed")

    hull = meshes["SM_Hull"]
    body = hull.get_editor_property("body_setup")
    agg = body.get_editor_property("agg_geom")
    elems = []
    for cx, cy, cz, sx, sy, sz in HULL_BOXES:
        e = unreal.KBoxElem()
        e.set_editor_property("center", unreal.Vector(cx, cy, cz))
        e.set_editor_property("rotation", unreal.Rotator(0.0, 0.0, 0.0))
        e.set_editor_property("x", sx)
        e.set_editor_property("y", sy)
        e.set_editor_property("z", sz)
        elems.append(e)
    agg.set_editor_property("box_elems", elems)
    body.set_editor_property("agg_geom", agg)
    try:
        hull.set_editor_property("customized_collision", True)
    except Exception:
        warn("could not mark the hull collision as customized (a reimport could replace it)")
    hull.modify()
    if sms.get_simple_collision_count(hull) != len(HULL_BOXES):
        raise Abort("hull collision has %d shapes, expected %d" % (sms.get_simple_collision_count(hull), len(HULL_BOXES)))
    log("SM_Hull: %d walkable collision boxes" % len(HULL_BOXES))

    for name, m in meshes.items():
        save(m)
        for sm in m.get_editor_property("static_materials"):
            mat = sm.get_editor_property("material_interface")
            if mat and mat.get_path_name().startswith(FOLDER):
                save(mat)
    log("meshes and their materials saved")

    # ------------------------------------------------------------------ 3. Blueprint components
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary

    def gather():
        found = {}
        for h in sub.k2_gather_subobject_data_for_blueprint(bp):
            d = lib.get_data(h)
            n = str(lib.get_variable_name(d))
            if n not in found:
                found[n] = (h, d)
        return found

    comps = gather()
    for needed in ("BoatMesh", "BuoyancyComponent", "SteeringWheelPivot_1", "SteeringWheelVisual_1", "SteeringWheelHitbox_1",
                   "MainSheetHandle", "JibSheetHandle", "WindFlagPivot"):
        if needed not in comps:
            raise Abort("component " + needed + " not found in the Blueprint")

    def obj(name):
        return lib.get_object_for_blueprint(comps[name][1], bp)

    boat_mesh = obj("BoatMesh")
    boat_mesh.set_editor_property("static_mesh", hull)
    if len(boat_mesh.get_editor_property("override_materials")) > 0:
        boat_mesh.set_editor_property("override_materials", [])
        log("BoatMesh: material overrides of the old model removed")
    log("BoatMesh: mesh set to SM_Hull")

    if "MastAndSails" not in comps:
        params = unreal.AddNewSubobjectParams(parent_handle=comps["BoatMesh"][0], new_class=unreal.StaticMeshComponent, blueprint_context=bp)
        result = sub.add_new_subobject(params)
        handle, fail = (result if isinstance(result, tuple) else (result, ""))
        if not lib.is_handle_valid(handle):
            raise Abort("could not add the MastAndSails component: " + str(fail))
        if not sub.rename_subobject(handle, unreal.Text("MastAndSails")):
            raise Abort("could not rename the new component to MastAndSails")
        comps = gather()
        log("MastAndSails component added under BoatMesh")
    mast = obj("MastAndSails")
    mast.set_editor_property("static_mesh", meshes["SM_Mast"])
    mast.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
    mast.set_editor_property("relative_rotation", unreal.Rotator(0, 0, 0))
    mast.set_editor_property("relative_scale3d", unreal.Vector(1, 1, 1))
    mast.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    mast.set_collision_profile_name("NoCollision")
    mast.set_editor_property("can_character_step_up_on", unreal.CanBeCharacterBase.ECB_NO)
    mast.set_editor_property("generate_overlap_events", False)
    log("MastAndSails: SM_Mast, no collision")

    pivot = obj("SteeringWheelPivot_1")
    pivot.set_editor_property("relative_location", WHEEL_CENTER)
    pivot.set_editor_property("relative_rotation", unreal.Rotator(0, 0, 0))
    pivot.set_editor_property("relative_scale3d", unreal.Vector(1, 1, 1))

    wheel = obj("SteeringWheelVisual_1")
    wheel.set_editor_property("static_mesh", meshes["SM_Wheel"])
    wheel.set_editor_property("override_materials", [])
    # The wheel mesh keeps the position it has in the model, so it is moved back by the pivot offset and turns around its hub.
    wheel.set_editor_property("relative_location", unreal.Vector(-WHEEL_CENTER.x, -WHEEL_CENTER.y, -WHEEL_CENTER.z))
    wheel.set_editor_property("relative_rotation", unreal.Rotator(0, 0, 0))
    wheel.set_editor_property("relative_scale3d", unreal.Vector(1, 1, 1))
    wheel.set_collision_profile_name("NoCollision")

    hitbox = obj("SteeringWheelHitbox_1")
    hitbox.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
    hitbox.set_editor_property("relative_rotation", unreal.Rotator(0, 0, 0))
    hitbox.set_editor_property("relative_scale3d", unreal.Vector(1, 1, 1))
    hitbox.set_editor_property("box_extent", WHEEL_HITBOX_EXTENT)
    log("steering wheel: SM_Wheel turning around its hub, grab box resized")

    obj("MainSheetHandle").set_editor_property("relative_location", MAIN_SHEET_HANDLE)
    obj("JibSheetHandle").set_editor_property("relative_location", JIB_SHEET_HANDLE)
    obj("WindFlagPivot").set_editor_property("relative_location", WIND_FLAG_PIVOT)
    log("sheet handles on the cockpit coamings, wind flag above the stern")

    buoy = obj("BuoyancyComponent")
    data = buoy.get_editor_property("buoyancy_data")
    old = list(data.get_editor_property("pontoons"))
    template = old[0] if old else unreal.SphericalPontoon()
    new = []
    for loc in PONTOONS:
        p = unreal.SphericalPontoon()
        p.set_editor_property("center_socket", template.get_editor_property("center_socket"))
        p.set_editor_property("relative_location", loc)
        p.set_editor_property("radius", PONTOON_RADIUS)
        new.append(p)
    data.set_editor_property("pontoons", new)
    buoy.set_editor_property("buoyancy_data", data)
    log("buoyancy: 4 pontoons placed under the new hull")

    cdo = unreal.get_default_object(bp.generated_class())
    if vec(cdo.get_editor_property("bow_axis_local")) != [0.0, -1.0, 0.0]:
        raise Abort("BowAxisLocal of the Blueprint is not (0,-1,0)")

    try:
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        log("Blueprint compiled")
    except AttributeError:
        warn("BlueprintEditorLibrary not available: the Blueprint will compile when it is opened")
    save(bp)
    log("Blueprint saved")

    # ------------------------------------------------------------------ 4. the boat in the level and the player start
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    boats = [a for a in actors if a.get_class().get_path_name() == BP_PATH + ".BP_SailingBoat_v2_C"]
    if len(boats) != 1:
        raise Abort("expected one BP_SailingBoat_v2 in the level, found %d" % len(boats))
    boat = boats[0]
    inst_mesh = boat.get_editor_property("boat_mesh")
    if inst_mesh.get_editor_property("static_mesh") != hull:
        inst_mesh.set_editor_property("static_mesh", hull)
        warn("the boat in the level had its own mesh setting; it now uses SM_Hull too")
    inst_buoy = boat.get_editor_property("buoyancy_component")
    inst_pontoons = [vec(p.get_editor_property("relative_location")) for p in inst_buoy.get_editor_property("buoyancy_data").get_editor_property("pontoons")]
    if inst_pontoons != [vec(v) for v in PONTOONS]:
        warn("the boat in the level still reports other pontoons than the Blueprint: " + str(inst_pontoons))

    starts = [a for a in actors if isinstance(a, unreal.PlayerStart)]
    if len(starts) != 1:
        raise Abort("expected one PlayerStart in the level, found %d" % len(starts))
    t = boat.get_actor_transform()
    start_loc = t.transform_location(PLAYER_START_OFFSET)
    start_rot = unreal.Rotator(0.0, 0.0, boat.get_actor_rotation().yaw + PLAYER_START_YAW_OFFSET)
    report["player_start_before"] = vec(starts[0].get_actor_location())
    starts[0].set_actor_location_and_rotation(start_loc, start_rot, False, True)
    report["player_start_after"] = vec(starts[0].get_actor_location()) + [round(starts[0].get_actor_rotation().yaw, 2)]
    log("PlayerStart moved to the cockpit floor behind the wheel")

    if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level():
        raise Abort("could not save the level")
    log("level saved")

    # ------------------------------------------------------------------ 5. read back what the boat in the level now has
    check = {"boat_location": vec(boat.get_actor_location()), "boat_yaw": round(boat.get_actor_rotation().yaw, 2)}
    for c in boat.get_components_by_class(unreal.SceneComponent):
        e = {"class": c.get_class().get_name(), "rel": vec(c.get_editor_property("relative_location"))}
        if isinstance(c, unreal.StaticMeshComponent):
            sm = c.get_editor_property("static_mesh")
            e["mesh"] = sm.get_name() if sm else None
            e["collision"] = str(c.get_collision_profile_name())
            e["mobility"] = str(c.get_editor_property("mobility"))
        if isinstance(c, unreal.BoxComponent):
            e["extent"] = vec(c.get_editor_property("box_extent"))
        check[c.get_name()] = e
    check["pontoons"] = [vec(p.get_editor_property("relative_location")) for p in inst_buoy.get_editor_property("buoyancy_data").get_editor_property("pontoons")]
    report["level_boat"] = check
    log("done")

except Abort as e:
    report["errors"].append("STOPPED: " + str(e))
    unreal.log_error("BoatModel step 2 stopped: " + str(e))
except Exception:
    report["errors"].append(traceback.format_exc())
    unreal.log_error("BoatModel step 2 failed: " + traceback.format_exc())

with open(os.path.join(RESULTS, "step2.json"), "w") as f:
    json.dump(report, f, indent=1, default=str)
unreal.log("BoatModel step 2 finished: errors=%d warnings=%d (see %s)" % (len(report["errors"]), len(report["warnings"]), os.path.join(RESULTS, "step2.json")))
