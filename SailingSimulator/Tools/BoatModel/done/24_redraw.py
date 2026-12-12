import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.editor_invalidate_viewports()
try:
    les.editor_set_game_view(les.editor_get_game_view())
except Exception as e:
    print("game view:", e)
print("viewports invalidated")
