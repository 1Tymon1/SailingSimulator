# The player's capsule should not take part in physics contacts with the boat (it acts like an immovable wall the rolling hull
# bounces off). Walking uses only collision queries, so set the capsule to Query Only; profile and responses stay the same.
import unreal
BP = "/Game/Movement/PlayerMovement/BP_Character"
bp = unreal.load_asset(BP)
cdo = unreal.get_default_object(bp.generated_class())
cap = cdo.get_editor_property("capsule_component")
print("before: profile", cap.get_collision_profile_name(), "| enabled", cap.get_collision_enabled(), "| object type", cap.get_collision_object_type())
cap.modify()
cap.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
cap2 = unreal.get_default_object(bp.generated_class()).get_editor_property("capsule_component")
print("after compile: profile", cap2.get_collision_profile_name(), "| enabled", cap2.get_collision_enabled(), "| object type", cap2.get_collision_object_type())
assert cap2.get_collision_enabled() == unreal.CollisionEnabled.QUERY_ONLY, "setting did not stick"
cm = unreal.get_default_object(bp.generated_class()).get_editor_property("character_movement")
assert cm.get_editor_property("enable_physics_interaction") is False
assert unreal.EditorAssetLibrary.save_loaded_asset(bp, False), "could not save BP_Character"
print("saved. ALL DONE")
