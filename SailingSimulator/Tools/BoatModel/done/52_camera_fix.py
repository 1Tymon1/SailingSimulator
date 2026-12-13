# The capsule is 8 cm lower at its centre (half height 88 -> 80), so the camera only needs to come down 8 cm relative to
# the capsule centre for the eyes to be 16 cm lower overall. Job 50 lowered it 16 cm; this sets it to 60.55 - 8 = 52.55.
import unreal
bp = unreal.EditorAssetLibrary.load_asset("/Game/Movement/PlayerMovement/BP_Character")
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary
cam = None
for h in sub.k2_gather_subobject_data_for_blueprint(bp):
    d = lib.get_data(h)
    if str(lib.get_variable_name(d)) == "Camera":
        cam = lib.get_object_for_blueprint(d, bp)
        break
loc = cam.get_editor_property("relative_location")
x, y, z = float(loc.x), float(loc.y), float(loc.z)
print("camera before (%.3f, %.3f, %.3f)" % (x, y, z))
if abs(z - 44.553555) > 0.01:
    raise RuntimeError("camera is not where job 50 left it")
cam.set_editor_property("relative_location", unreal.Vector(x, y, 52.553555))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
z2 = float(cam.get_editor_property("relative_location").z)
print("camera after z %.3f" % z2)
if abs(z2 - 52.553555) > 0.01:
    raise RuntimeError("camera did not move")
if not unreal.EditorAssetLibrary.save_loaded_asset(bp, False):
    raise RuntimeError("could not save BP_Character")
print("saved: eyes 80 + 52.55 = 132.6 cm above the feet at level gaze (were 88 + 60.55 = 148.6)")
