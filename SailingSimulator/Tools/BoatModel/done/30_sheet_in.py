import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
b = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.SailingBoat_v2)[0]
b.set_sheet(unreal.BoatControl.MAIN_SHEET, 1.0)
print("main sheet hauled in fully")
