import pm4py
import pandas as pd
import time

def event_log_preparation(input_path, output_path):
    start_time = time.time()

    # load & transform into dataframe
    log = pm4py.read_xes(input_path)
    df = pm4py.convert_to_dataframe(log)

    # standardize the time
    df['time:timestamp'] = pd.to_datetime(df['time:timestamp'], utc=True)

    # 1. case:Item Category: 3-way matching, invoice before goods receipt
    cond_category = df["case:Item Category"] == "3-way match, invoice before GR"
    df_step1 = df[cond_category]

    # 2. concept:name: Activities without SRM
    srm = df_step1["concept:name"].str.contains("SRM", na=False)
    srm_ids = df_step1[srm]["case:concept:name"].unique()
    df_step2 = df_step1[~df_step1["case:concept:name"].isin(srm_ids)]

    # 3. case:Item Type: Standard
    cond_type = df_step2["case:Item Type"] == "Standard"
    df_step3 = df_step2[cond_type]

    # 4. Case start time between 2018-01-01 to 2019-01-28
    case_start_times = df_step3.groupby('case:concept:name')['time:timestamp'].min()
    valid_timeframe_cases = case_start_times[
    (case_start_times >= '2018-01-01 00:00:00+00:00') & 
    (case_start_times <= '2019-01-28 23:59:59+00:00')
    ].index
    df_step4 = df_step3[df_step3['case:concept:name'].isin(valid_timeframe_cases)]

    # extract the first 100 cases for the evaluation:
    # top_100_case_ids = df_step4["case:concept:name"].unique()[:100]
    # df_step4 = df_step4[df_step4["case:concept:name"].isin(top_100_case_ids)]

    pm4py.write_xes(df_step4, output_path)
    end_time = time.time()


    print(f"The preparation of the event log is finished! The total preparation time is {end_time - start_time:.2f} seconds")


if __name__ == "__main__":
    original_event_log = r"C:\Users\USER\Downloads\HyBridgePM\data\input\full-log.xml"
    output_xes_path = r"C:\Users\USER\Downloads\HyBridgePM\data\input\event_log.xes"
    event_log_preparation(original_event_log, output_xes_path)
