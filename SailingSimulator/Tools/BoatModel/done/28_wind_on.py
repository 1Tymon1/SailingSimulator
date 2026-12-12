# Starts the scenario and adds 3 Beaufort of wind on top of the ramp (operator + key), main sheet at 60 %.
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
gs = unreal.GameplayStatics
m = gs.get_all_actors_of_class(w, unreal.SailingSimulationManager)[0]
m.start_or_resume()
m.adjust_wind_override(3.0)
b = gs.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
b.set_sheet(unreal.BoatControl.MAIN_SHEET, 0.6)
print("state", m.get_state(), "beaufort now", m.get_beaufort())
