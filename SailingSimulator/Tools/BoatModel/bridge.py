# Editor bridge for this session: about once a second it runs the *.py job files placed in Tools/BoatModel/queue,
# writes their printed output to Tools/BoatModel/results/<job>.txt and moves the job to Tools/BoatModel/done.
# It only looks at that one folder. It stops when the editor closes, or when a file named STOP is put in the queue folder.
import unreal, os, io, time, traceback, builtins, contextlib

BASE = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools", "BoatModel")
QUEUE = os.path.join(BASE, "queue")
DONE = os.path.join(BASE, "done")
RESULTS = os.path.join(BASE, "results")
for d in (QUEUE, DONE, RESULTS):
    os.makedirs(d, exist_ok=True)

# Running this file again replaces the previous bridge instead of adding a second one.
if getattr(builtins, "_boat_bridge_handle", None) is not None:
    unreal.unregister_slate_post_tick_callback(builtins._boat_bridge_handle)
    builtins._boat_bridge_handle = None

_state = {"next": 0.0, "busy": False}

def _run_job(path):
    name = os.path.splitext(os.path.basename(path))[0]
    out = io.StringIO()
    t0 = time.time()
    status = "OK"
    unreal.log("BoatModel bridge: running job " + name)
    try:
        with open(path, "r", encoding="utf-8") as f:
            code = f.read()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            exec(compile(code, path, "exec"), {"__name__": "__boat_job__", "__file__": path})
    except Exception:
        status = "FAILED"
        out.write("\n" + traceback.format_exc())
    with open(os.path.join(RESULTS, name + ".txt"), "w", encoding="utf-8") as f:
        f.write("STATUS %s (%.1f s)\n" % (status, time.time() - t0))
        f.write(out.getvalue())
    os.replace(path, os.path.join(DONE, os.path.basename(path)))
    unreal.log("BoatModel bridge: job %s %s" % (name, status))

def _tick(delta_seconds):
    now = time.time()
    if _state["busy"] or now < _state["next"]:
        return
    _state["next"] = now + 1.0
    stop = os.path.join(QUEUE, "STOP")
    if os.path.exists(stop):
        unreal.unregister_slate_post_tick_callback(builtins._boat_bridge_handle)
        builtins._boat_bridge_handle = None
        os.remove(stop)
        unreal.log("BoatModel bridge stopped.")
        return
    jobs = sorted(f for f in os.listdir(QUEUE) if f.endswith(".py"))
    if not jobs:
        return
    _state["busy"] = True
    try:
        _run_job(os.path.join(QUEUE, jobs[0]))
    finally:
        _state["busy"] = False

builtins._boat_bridge_handle = unreal.register_slate_post_tick_callback(_tick)
with open(os.path.join(RESULTS, "bridge_started.txt"), "w") as f:
    f.write(time.strftime("%Y-%m-%d %H:%M:%S"))
unreal.log("BoatModel bridge running. Watching " + QUEUE)
