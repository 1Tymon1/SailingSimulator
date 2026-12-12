# Read-only: dumps the current boat Blueprint, its mesh collision and the level placement to Saved/BoatModel/inspect.json
import unreal, json, os, traceback

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(OUT_DIR, exist_ok=True)
report = {"errors": []}

def err(where):
    report["errors"].append(where + ": " + traceback.format_exc(limit=2))

def vec(v):
    return [round(v.x, 3), round(v.y, 3), round(v.z, 3)]

def rot(r):
    return [round(r.pitch, 3), round(r.yaw, 3), round(r.roll, 3)]

def gp(obj, name, default=None):
    try:
        return obj.get_editor_property(name)
    except Exception:
        return default

def mesh_info(mesh):
    info = {"path": mesh.get_path_name()}
    try:
        b = mesh.get_bounding_box()
        info["bbox_min"] = vec(b.min); info["bbox_max"] = vec(b.max)
    except Exception: err("bbox")
    try:
        bs = gp(mesh, "body_setup")
        if bs:
            ag = gp(bs, "agg_geom")
            info["collision_trace_flag"] = str(gp(bs, "collision_trace_flag"))
            info["boxes"] = [[vec(gp(e, "center")), rot(gp(e, "rotation")), gp(e, "x"), gp(e, "y"), gp(e, "z")] for e in gp(ag, "box_elems", [])]
            info["spheres"] = len(gp(ag, "sphere_elems", []))
            info["capsules"] = len(gp(ag, "sphyl_elems", []))
            info["convex"] = len(gp(ag, "convex_elems", []))
    except Exception: err("collision " + mesh.get_name())
    try:
        ns = gp(mesh, "nanite_settings")
        info["nanite"] = bool(gp(ns, "enabled")) if ns else None
    except Exception: err("nanite")
    try:
        info["materials"] = len(gp(mesh, "static_materials", []))
    except Exception: err("materials")
    return info

def comp_info(c):
    d = {"class": c.get_class().get_name()}
    for p in ("relative_location", "relative_rotation", "relative_scale3d"):
        v = gp(c, p)
        if v is not None:
            d[p] = vec(v) if p != "relative_rotation" else rot(v)
    for p in ("absolute_location", "absolute_rotation", "absolute_scale"):
        v = gp(c, p)
        if v is not None: d[p] = bool(v)
    try: d["collision_profile"] = str(c.get_collision_profile_name())
    except Exception: pass
    try: d["collision_enabled"] = str(c.get_collision_enabled())
    except Exception: pass
    try:
        resp = {}
        for ch in ("ECC_VISIBILITY", "ECC_CAMERA", "ECC_PAWN", "ECC_WORLD_STATIC", "ECC_WORLD_DYNAMIC", "ECC_PHYSICS_BODY"):
            resp[ch] = str(c.get_collision_response_to_channel(getattr(unreal.CollisionChannel, ch)))
        d["responses"] = resp
    except Exception: pass
    sm = gp(c, "static_mesh")
    if sm: d["static_mesh"] = mesh_info(sm)
    be = gp(c, "box_extent")
    if be is not None: d["box_extent"] = vec(be)
    bi = gp(c, "body_instance")
    if bi is not None:
        d["body"] = {k: str(gp(bi, k)) for k in ("simulate_physics", "lock_x_rotation", "lock_y_rotation", "lock_z_rotation", "override_mass", "mass_in_kg_override", "linear_damping", "angular_damping", "enable_gravity")}
    try: d["visible"] = bool(gp(c, "visible")); d["hidden_in_game"] = bool(gp(c, "hidden_in_game"))
    except Exception: pass
    try: d["can_character_step_up_on"] = str(gp(c, "can_character_step_up_on"))
    except Exception: pass
    bd = gp(c, "buoyancy_data")
    if bd is not None:
        d["buoyancy"] = {
            "pontoons": [{"loc": vec(gp(p, "relative_location")), "radius": gp(p, "radius"), "socket": str(gp(p, "center_socket"))} for p in gp(bd, "pontoons", [])],
            "coefficient": gp(bd, "buoyancy_coefficient"), "damp": gp(bd, "buoyancy_damp"), "damp2": gp(bd, "buoyancy_damp2"),
            "center_on_com": gp(bd, "center_pontoons_on_com"), "max_force": gp(bd, "max_buoyant_force"),
        }
    tags = gp(c, "component_tags")
    if tags: d["tags"] = [str(t) for t in tags]
    return d

def dump_blueprint(path):
    out = {"path": path, "components": []}
    bp = unreal.load_asset(path)
    if not bp:
        out["missing"] = True
        return out
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    handles = sub.k2_gather_subobject_data_for_blueprint(bp)
    names = {}
    datas = []
    for h in handles:
        data = lib.get_data(h)
        datas.append((h, data))
        names[str(h)] = str(lib.get_variable_name(data))
    for h, data in datas:
        entry = {"name": str(lib.get_variable_name(data))}
        try:
            parent = lib.get_parent_handle(data)
            pdata = lib.get_data(parent) if lib.is_handle_valid(parent) else None
            entry["parent"] = str(lib.get_variable_name(pdata)) if pdata and lib.is_valid(pdata) else None
        except Exception: err("parent " + entry["name"])
        entry["native"] = bool(lib.is_native_component(data)); entry["inherited"] = bool(lib.is_inherited_component(data))
        entry["is_actor"] = bool(lib.is_actor(data)); entry["root"] = bool(lib.is_root_component(data))
        try:
            obj = lib.get_object_for_blueprint(data, bp)
            if obj and isinstance(obj, unreal.ActorComponent):
                entry.update(comp_info(obj))
            elif obj:
                entry["object_class"] = obj.get_class().get_name()
        except Exception: err("object " + entry["name"])
        out["components"].append(entry)
    try:
        cdo = unreal.get_default_object(bp.generated_class())
        props = {}
        for p in ("bow_axis_local", "auto_hull_size_from_pontoons", "hull_length_cm", "hull_beam_cm", "displacement_kg", "auto_place_rig_components",
                  "show_sheet_labels", "max_steering_wheel_angle", "enable_heel_and_pitch", "level_pontoons", "attitude_inertia_scale", "max_speed"):
            v = gp(cdo, p)
            if v is not None:
                props[p] = vec(v) if isinstance(v, unreal.Vector) else (v if isinstance(v, (int, float, bool)) else str(v))
        out["defaults"] = props
        out["parent_class"] = bp.get_editor_property("parent_class").get_name()
    except Exception: err("cdo " + path)
    return out

try:
    for p in ("/Game/Movement/SailingBoatMovement/BP_SailingBoat_v2", "/Game/Movement/SailingBoatMovement/BP_SailingBoat_v3",
              "/Game/Movement/SailingBoatMovement/New_boat_2/BP_SailingBoat_Clean"):
        try: report[p.split("/")[-1]] = dump_blueprint(p)
        except Exception: err("bp " + p)
except Exception: err("blueprints")

try:
    ch = unreal.load_asset("/Game/Movement/PlayerMovement/BP_Character")
    cdo = unreal.get_default_object(ch.generated_class())
    cap = cdo.get_editor_property("capsule_component")
    cm = cdo.get_editor_property("character_movement")
    report["character"] = {"half_height": cap.get_unscaled_capsule_half_height(), "radius": cap.get_unscaled_capsule_radius(),
                           "max_step_height": gp(cm, "max_step_height"), "walkable_floor_angle": gp(cm, "walkable_floor_angle")}
except Exception: err("character")

try:
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    report["world"] = world.get_path_name()
    acts = []
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        cn = a.get_class().get_name()
        if any(k in cn for k in ("Sailing", "PlayerStart", "WaterBody", "WaterZone", "BoatSphere", "Simulation")):
            e = {"label": a.get_actor_label(), "class": cn, "location": vec(a.get_actor_location()), "rotation": rot(a.get_actor_rotation()), "scale": vec(a.get_actor_scale3d())}
            if "Sailing" in cn and isinstance(a, unreal.Actor):
                try:
                    bm = a.get_editor_property("boat_mesh")
                    e["boat_mesh"] = comp_info(bm)
                    e["bow_axis_local"] = vec(a.get_editor_property("bow_axis_local"))
                    bc = a.get_editor_property("buoyancy_component")
                    e["buoyancy"] = comp_info(bc).get("buoyancy")
                except Exception: err("instance " + e["label"])
            acts.append(e)
    report["level_actors"] = acts
except Exception: err("level")

# ---------------------------------------------------------------- import the new model (new assets only, nothing existing is changed)
DEST = "/Game/Movement/SailingBoatMovement/New_boat_2/Sailboat_hull"
FBX = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()),
                   "Movement", "SailingBoatMovement", "New_boat_2", "Sailboat_hull", "sailing_hull.fbx")
try:
    report["fbx"] = FBX
    report["before_import"] = [str(a) for a in unreal.EditorAssetLibrary.list_assets(DEST, recursive=True, include_folder=False)]
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", FBX)
    task.set_editor_property("destination_path", DEST)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    task.set_editor_property("async_", False)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    report["imported_paths"] = [str(p) for p in task.get_editor_property("imported_object_paths")]
    assets = [str(a) for a in unreal.EditorAssetLibrary.list_assets(DEST, recursive=True, include_folder=False)]
    report["after_import"] = assets
    meshes = {}
    for a in assets:
        obj = unreal.EditorAssetLibrary.load_asset(a)
        if isinstance(obj, unreal.StaticMesh):
            mi = mesh_info(obj)
            sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
            try:
                mi["lod0_build_scale"] = vec(sms.get_lod_build_settings(obj, 0).get_editor_property("build_scale3d"))
            except Exception: err("build settings " + a)
            try:
                mi["slot_names"] = [str(m.get_editor_property("material_slot_name")) for m in obj.get_editor_property("static_materials")]
            except Exception: err("slots " + a)
            meshes[obj.get_name()] = mi
        else:
            report.setdefault("other_assets", []).append([a, obj.get_class().get_name() if obj else None])
    report["new_meshes"] = meshes
except Exception: err("import")

with open(os.path.join(OUT_DIR, "step1.json"), "w") as f:
    json.dump(report, f, indent=1, default=str)
unreal.log("BoatModel step 1 done: " + os.path.join(OUT_DIR, "step1.json") + " errors=" + str(len(report["errors"])))
