# Player view, looking up at the boom and the mainsail.
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pc = unreal.GameplayStatics.get_player_controller(w, 0)
b = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
yaw = b.get_actor_rotation().yaw - 90.0 + -75.0
pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=30.0, yaw=yaw))
unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, "sail_port_b.png")
print("screenshot sail_port_b requested, control yaw %.1f" % yaw)
