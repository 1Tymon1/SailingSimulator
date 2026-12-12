# Runs step 2 from its own location so its report goes to Tools/BoatModel/results/step2.json
import os, runpy
runpy.run_path(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "step2_apply_new_model.py"), run_name="__boat_job__")
