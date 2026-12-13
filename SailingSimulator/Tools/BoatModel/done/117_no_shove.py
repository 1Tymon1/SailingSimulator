# The player character must not shove the boat (the boat is only 400 kg in the physics; a walking character pushed it up to 28 kn
# and could drive it under the waves). Turn off the character movement's physics interaction in BP_Character and save.
import unreal
BP = "/Game/Movement/PlayerMovement/BP_Character"
bp = unreal.load_asset(BP)
cdo = unreal.get_default_object(bp.generated_class())
cm = cdo.get_editor_property("character_movement")
print("before: physics interaction", cm.get_editor_property("enable_physics_interaction"), "| push force factor", cm.get_editor_property("push_force_factor"),
      "| standing downward force scale", cm.get_editor_property("standing_downward_force_scale"))
cm.modify()
cm.set_editor_property("enable_physics_interaction", False)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
cm2 = unreal.get_default_object(bp.generated_class()).get_editor_property("character_movement")
v = cm2.get_editor_property("enable_physics_interaction")
print("after compile: physics interaction", v)
assert v is False, "setting did not stick"
assert unreal.EditorAssetLibrary.save_loaded_asset(bp, False), "could not save BP_Character"
print("saved. ALL DONE")
