# Stops the leftover tick callback of job 113 and ends Play if it is still running.
import unreal, builtins
h = getattr(builtins, "_eye", None)
print("callback handle:", h)
if h is not None:
    try:
        unreal.unregister_slate_post_tick_callback(h)
        print("unregistered")
    except Exception as e:
        print("unregister failed:", e)
    builtins._eye = None
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
print("game world running:", bool(w))
if w:
    unreal.SystemLibrary.execute_console_command(w, "t.MaxFPS 0")
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
