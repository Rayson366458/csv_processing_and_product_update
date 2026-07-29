import subprocess

subprocess.run(["python", "Data_Cleaning.py"])
subprocess.run(["python", "build_work_list.py"])
subprocess.run(["python", "apply_all_patches.py"])
subprocess.run(["python", "build_rationale_worklist.py"])
subprocess.run(["python", "apply_all_patches.py"])
subprocess.run(["python", "Wrap_Up.py"])