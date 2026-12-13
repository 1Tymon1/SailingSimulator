# Find which wave object the ocean really uses, rebuild its wave list and save the level.
import unreal, math
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ocean = [a for a in eas.get_all_level_actors() if a.get_class().get_name() == "WaterBodyOcean"][0]
comp = ocean.get_water_body_component() if hasattr(ocean, "get_water_body_component") else ocean.get_component_by_class(unreal.WaterBodyComponent)
def info(tag, w):
    if w is None:
        print(tag, "None"); return
    g = w.get_editor_property("gerstner_wave_generator")
    lst = w.get_editor_property("gerstner_waves")
    hs = 4.0 * math.sqrt(sum(float(x.get_editor_property("amplitude")) ** 2 for x in lst) / 2.0) / 100.0
    print(tag, w.get_path_name(), "| gen", g.get_path_name(), "%.2f..%.2f" % (g.get_editor_property("min_amplitude"), g.get_editor_property("max_amplitude")), "| Hs %.2f" % hs)
a_w = ocean.get_editor_property("water_waves")
info("actor.water_waves:", a_w)
for n in ["water_waves"]:
    try:
        info("component.%s:" % n, comp.get_editor_property(n))
    except Exception as e:
        print("component has no", n, e)
try:
    info("component.get_water_waves():", comp.get_water_waves())
except Exception as e:
    print("no get_water_waves:", e)
try:
    info("actor.get_water_waves():", ocean.get_water_waves())
except Exception as e:
    print("no actor get_water_waves:", e)
