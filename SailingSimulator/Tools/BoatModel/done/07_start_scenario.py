import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mgr = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.SailingSimulationManager)
print("managers:", len(mgr))
mgr[0].start_or_resume()
print("state now:", mgr[0].get_state(), "game paused:", unreal.GameplayStatics.is_game_paused(w))
