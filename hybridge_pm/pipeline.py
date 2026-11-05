import os
import warnings

# Ignore the warnings from external libraries but keep the error messages
warnings.filterwarnings("ignore")

# Replace your output folder paths here:
output_dir_artifacts = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts"
output_dir_results = r"C:\Users\USER\Downloads\HyBridgePM\data\output\results"

# Replace your input file paths for BPMN diagram, event log, and SOP text here:
bpmn_path = r"C:\Users\USER\Downloads\HyBridgePM\data\input\bpmn_diagram.bpmn" 
event_log_path = r"C:\Users\USER\Downloads\HyBridgePM\data\input\event_log.xes"
sop_path = r"C:\Users\USER\Downloads\HyBridgePM\data\input\sop.txt" 

if __name__ == "__main__":
    from hybridge_pm.mas import app

    # Create the output folders if they don't exist
    os.makedirs(output_dir_artifacts, exist_ok=True)
    os.makedirs(output_dir_results, exist_ok=True)

    try:
        print("Start HyBridgePM pipeline...\n")

        app.invoke({
            "prompt": "",
            "ai_answer": "",
            "bpmn": bpmn_path,
            "event_log": event_log_path,
            "sop": sop_path,
            "output_artifacts": output_dir_artifacts,
            "output_results": output_dir_results
        })

        print("\nHyBridge_PM has successfully finished the hybrid conformance check!")

    except FileNotFoundError:
        print("File not found. Please check the path and try again.")