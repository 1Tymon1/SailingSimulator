# Read-only: every actor class in the level (looking for anything else that touches the waves).
import unreal, collections
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
c = collections.Counter(a.get_class().get_path_name() for a in eas.get_all_level_actors())
for k, v in sorted(c.items()):
    print(v, k)
