import pm4py
import pandas as pd
import os
from hybridge_pm.state import AgentState
from pm4py.objects.log.obj import EventLog
import json


# Find out the column name by giving the dictionary of case_id, activity, timestamp
def guess_column(columns: list, aliases: list) -> str:
    cols_lower = {str(col).lower().strip(): col for col in columns}
    
    for alias in aliases:
        if alias in cols_lower:
            return cols_lower[alias]  
    return None


# Read event log of xes or csv input.
def read_event_log(file_path: str, override_case=None, override_activity=None, override_timestamp=None):
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found at: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()

    if ext == '.xes':
        print(f"Reading XES Event Log: {file_path}...\n")
        log = pm4py.read_xes(file_path)

        if isinstance(log, pd.DataFrame):
            log = pm4py.convert_to_event_log(log)
            
        return log

    elif ext == '.csv':
        print(f"Reading CSV Event Log: {file_path}...\n")
        df = pm4py.read_csv(file_path)

        # Dictionaries for the common names
        CASE_ALIASES = ['case:concept:name', 'case_id', 'caseid', 'trace_id', 'traceid', 'id', 'case']
        ACT_ALIASES = ['concept:name', 'activity', 'task', 'event', 'action', 'name', 'activity_name']
        TIME_ALIASES = ['time:timestamp', 'timestamp', 'time', 'date', 'start_time', 'complete_time', 'datetime']

        # User can give the correct column names or use the built-in dictionary above
        case_col = override_case or guess_column(df.columns, CASE_ALIASES)
        activity_col = override_activity or guess_column(df.columns, ACT_ALIASES)
        timestamp_col = override_timestamp or guess_column(df.columns, TIME_ALIASES)

        if not all([case_col, activity_col, timestamp_col]):
            missing = []
            if not case_col: missing.append("Case ID")
            if not activity_col: missing.append("Activity")
            if not timestamp_col: missing.append("Timestamp")
            raise ValueError(f"CSV column detection failed:{', '.join(missing)}。\n"
                             f"Here is the column name list: {list(df.columns)}\n"
                             f"Please in Pipeline state enter the values maunally.")
            
        print(f"Detection successful! -> Case='{case_col}', Activity='{activity_col}', Timestamp='{timestamp_col}'")

        # Transform it into DataFrame:
        df = pm4py.format_dataframe(df, case_id=case_col, activity_key=activity_col, timestamp_key=timestamp_col)
        log = pm4py.convert_to_event_log(df)
        return log

    else: 
        raise ValueError(f"{ext} format is not supported. Please use .xes or .csv file.")

def imperative_check(state: AgentState):

    print("Step 1: Start BPMN-to_PertriNet Transformer & Imperative Conformance Engine...\n")

    bpmn_path = state.get("bpmn")
    event_log_path = state.get("event_log")

    # prepare the colum names for log_parser
    case_col = state.get("csv_case_col")
    activity_col = state.get("csv_activity_col")
    timestamp_col = state.get("csv_timestamp_col")

    # Output route
    output_dir = state.get("output_artifacts")
    output_xes_path = os.path.join(output_dir, "non_happy_path_event_log.xes")
    output_json_path = os.path.join(output_dir, "statistics_happy_path_cases.json")

    bpmn_graph = pm4py.read_bpmn(bpmn_path)
    net, initial_marking, final_marking = pm4py.convert_to_petri_net(bpmn_graph)
    
    log = read_event_log(
        event_log_path,
        override_case=case_col,
        override_activity=activity_col,
        override_timestamp=timestamp_col
    )

    print("Running Imperative Conformance Check against BPMN process flow...")
    alignments = pm4py.conformance_diagnostics_alignments(log, net, initial_marking, final_marking)

    unhappy_cases = []
    unhappy_fitness_sum = 0.0
    happy_cases_count = 0
    total_cases = len(alignments)

    for index, align_result in enumerate(alignments):
        fitness = align_result['fitness']
        if fitness >= 1.0:
            happy_cases_count += 1
        else:
            unhappy_cases.append(log[index])
            unhappy_fitness_sum += fitness

    unhappy_cases_count = len(unhappy_cases)
    avg_unhappy_fitness = (unhappy_fitness_sum / unhappy_cases_count) if unhappy_cases_count > 0 else 0.0

    # save the unhappy path cases
    unhappy_log = EventLog(unhappy_cases)
    pm4py.write_xes(unhappy_log, output_xes_path)
    print(f"Unhappy Cases Log is exported at:{output_xes_path}\n")

    state["unhappy_path_event_log"] = output_xes_path

    # create the statistics JSON
    stats_data = [{
        "Total of Cases": total_cases,
        "No. of Happy-Path Cases": happy_cases_count,
        "No. of Non-Happy-Path Cases": unhappy_cases_count,
        "Fitness of Non-Happy-Path Cases": round(avg_unhappy_fitness, 2)
    }]

    stats_json_str = json.dumps(stats_data, indent=4)
    with open(output_json_path, 'w', encoding='utf-8') as f:
        f.write(stats_json_str)
    print(f"The imperative conformance statistics is successfully exported at: {output_json_path}\n")

    state["imp_statistics_text"] = stats_json_str

    # free the memory
    state["bpmn"] = ""
    state["event_log"] = ""

    return state

# Self-test
if __name__ == "__main__":
    # Replace your input file paths for BPMN diagram and event log here:
    bpmn_path = r"C:\Users\USER\Downloads\HyBridgePM\data\input\bpmn_diagram.bpmn" 
    event_log_path = r"C:\Users\USER\Downloads\HyBridgePM\data\input\event_log.xes"
    # Replace your output folder here:
    output_dir_artifacts = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts"
    os.makedirs(output_dir_artifacts, exist_ok=True)

    mock_state = {
        "bpmn": bpmn_path,
        "event_log": event_log_path,
        "output_artifacts": output_dir_artifacts
    }

    update_state = imperative_check(mock_state)
    print("Test is finished as below:\n")
    print(update_state["imp_statistics_text"])


    