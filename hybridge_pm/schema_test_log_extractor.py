from hybridge_pm.state import AgentState
import os
import pm4py
import pandas as pd
import json
import random

def extract_schema_and_test_log(state: AgentState):

    print("Step 2: Start Schema & Test Log Extractor...\n")

    unhappy_path_event_log_path = state.get("unhappy_path_event_log")

    # Output route
    output_dir = state.get("output_artifacts")
    output_xes_path = os.path.join(output_dir, "test_event_log.xes")
    output_json_path = os.path.join(output_dir, "schema.json")

    log = pm4py.read_xes(unhappy_path_event_log_path)

    df = pm4py.convert_to_dataframe(log)

    case_col = "case:concept:name"
    activity_col = "concept:name"
    timestamp_col = "time:timestamp"
    resource_col = "org:resource"

    time_format_str = "Unknown"
    if timestamp_col in df.columns and not df[timestamp_col].dropna().empty:
        sample_time = df[timestamp_col].dropna().iloc[0]
        time_format_str = f"pandas timestamp / ISO ({sample_time})"

    unique_activities = df[activity_col].dropna().unique().tolist() if activity_col in df.columns else []
    unique_resources = df[resource_col].dropna().unique().tolist() if resource_col in df.columns else []

    # Define schema template
    schema_dict = {
        "column_names_types": {col: str(df[col].dtype) for col in df.columns},
        "time_format": time_format_str,
        "case_id_column": case_col,
        "activity_column": activity_col,
        "timestamp_column": timestamp_col,
        "total_cases": int(df[case_col].nunique()) if case_col in df.columns else 0,
        "total_events": int(len(df)),
        "unique_activities": unique_activities,
        "unique_resources": unique_resources
    }

    schema_json_str = json.dumps(schema_dict, indent=4)
    with open(output_json_path, 'w', encoding='utf-8') as f:
        f.write(schema_json_str)
    print(f"Schema is successfully exported at:{output_json_path}\n")

    state["schema_text"] = schema_json_str

    print("Sampling cases from the unhappy-path event log maximal to 1000 cases...\n")

    unique_cases = df['case:concept:name'].unique()
    total_cases = len(unique_cases)
    print(f"The event log has {total_cases} Cases.")
    
    if total_cases > 1000:

        sampled_cases = random.sample(list(unique_cases), 1000)
        sampled_df = df[df['case:concept:name'].isin(sampled_cases)].copy()
        print(f"1000 sampled cases are succesfully extracted!")
    else:
        sampled_df = df.copy()
        print(f"The event log has less then 1001 cases. All the cases remain.")
    
    print(f"Exporting the event log for the sampled cases...\n")
    pm4py.write_xes(sampled_df, output_xes_path)
    print(f"The sampled event log is saved at: {output_xes_path}\n")

    state["test_event_log"] = output_xes_path

    return state

# Self-test
if __name__ == "__main__":
    # Replace your input file path for unhappy-path event log here:
    unhappy_path_event_log_path = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts\non_happy_path_event_log.xes"
    # Replace your output file path for test event log here:
    test_event_log_path = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts\test_event_log.xes"

    output_dir_artifacts = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts"
    os.makedirs(output_dir_artifacts, exist_ok=True)

    mock_state = {
        "unhappy_path_event_log": unhappy_path_event_log_path,
        "test_event_log": test_event_log_path,
        "output_artifacts": output_dir_artifacts
    }

    update_state = extract_schema_and_test_log(mock_state)
    print("Schema Extract Test is finished as below:\n")
    print(update_state["schema_text"])