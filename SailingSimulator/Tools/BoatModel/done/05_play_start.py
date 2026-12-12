import unreal, time
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
print("in play already:", les.is_in_play_in_editor())
les.editor_request_begin_play()
print("play requested at", time.strftime("%H:%M:%S"))
