import subprocess
# Execution order:
# 1. (Data_Cleaning.py) Turn all the 產品盡職調查評估 (*).csv and F*.csv into test_*.csv
# 2. (build_work_list) Create work_list_chunk_*.csv for filler.py to fill. Output: work_list_chunk_*.csv
# 3. (filler.py) Fill in the missing column, will directly change the work_list_chunk_* to update the completion status - completed work in work_list will be deleted. Output patch_work_list_chunk_code_*.csv
# 4. (apply_all_patches.py) Modify the test_*.csv base on patch_work_list_chunk_code_*.csv
# 5. (regroup_work_list_chunk.py) Regroup the work_list_chunk_*.csv to 60 line max per., same asset type, for easier agent processing (recommend per subagent per chunk is 60 line of request)
# 6. (FILLER AGENT) Create the patch list that allows apply_all_patches.py to fill in the missing column that cannot be scrapped by python code (filler.py) Ouput patch_work_list_chunk of modification document.
# 7. (apply_all_patches.py) Modify the test_*.csv base on patch_work_list_chunk_*.csv
# 8. (build_rationale_worklist.py) Base on the test_*.csv information, create rationale_work_list.csv for RATIONALE AGENT to understand the task and background to fill in. Output: rationale_work_list.csv
# 9. (RATIONALE AGENT) Create the patch list that allows apply_all_patches.py to fill in the missing rationale. Output: patch_work_list_chunk_rationale_*.csv
# 10 (apply_all_patches.py) Modify the test_*.csv base on patch_work_list_chunk_rationale_*.csv
# 11. (Wrap_Up.py) Clear the test_*.csv to a similar format of 產品盡職調查評估 (*).csv

subprocess.run(["python", "Data_Cleaning.py"])
subprocess.run(["python", "build_work_list.py"])
subprocess.run(["python", "filler.py"])
subprocess.run(["python", "apply_all_patches.py"])
subprocess.run(["python", "regroup_work_list_chunks.py"])
# FILLER AGENT #
subprocess.run(["python", "apply_all_patches.py"])
subprocess.run(["python", "build_rationale_worklist.py"])
# RATIONALE AGENT #
subprocess.run(["python", "apply_all_patches.py"])
subprocess.run(["python", "Wrap_Up.py"])