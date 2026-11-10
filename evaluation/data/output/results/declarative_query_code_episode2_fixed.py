import sys
import json
import pandas as pd
import pm4py

# 1. Load event log
log_path = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts\non_happy_path_event_log.xes"
event_log = pm4py.read_xes(log_path)
df = pm4py.convert_to_dataframe(event_log)

# Ensure proper data types
df['time:timestamp'] = pd.to_datetime(df['time:timestamp'])
case_col = 'case:concept:name'
activity_col = 'concept:name'
resource_col = 'org:resource'

total_cases = df[case_col].nunique()

# DO NOT MODIFY THE FOLLOWING 3 LINES
print("Evaluating Process Atom 1...", flush=True)
# ACTION APPLICABILITY: purchase items belonging to categories that require physical goods receipt verification
# ACTION RULE: [Activity] exists(Goods Receipt)
# Write your query logic here to find compliant cases:
# (You MUST define a set of compliant case IDs named exactly `pa1_compliant`)
# Map "Goods Receipt" to unique activity "Record Goods Receipt"
gr_cases = df[(df[activity_col] == 'Record Goods Receipt')][case_col].unique()
req_verif_mask = df['case:GR-Based Inv. Verif.'].fillna(False) == True
# Cases requiring verification must contain 'Record Goods Receipt'
cases_requiring_verif = df[req_verif_mask][case_col].unique()
pa1_compliant = set(df[~req_verif_mask][case_col].unique()).union(set(gr_cases))


# DO NOT MODIFY THE FOLLOWING 3 LINES
print("Evaluating Process Atom 2...", flush=True)
# ACTION APPLICABILITY: standard procurement items entering the financial accounting workflow
# ACTION RULE: [Activity] exists(Invoice Registration)
# Write your query logic here to find compliant cases:
# (You MUST define a set of compliant case IDs named exactly `pa2_compliant`)
# Map "Invoice Registration" to "Record Invoice Receipt" or "Vendor creates invoice"
inv_activities = ['Record Invoice Receipt', 'Vendor creates invoice']
pa2_compliant = set(df[df[activity_col].isin(inv_activities)][case_col].unique())


# DO NOT MODIFY THE FOLLOWING 3 LINES
print("Evaluating Process Atom 3...", flush=True)
# ACTION APPLICABILITY: purchase order permits early invoicing with GR-based invoice verification flag disabled and invoice is registered earlier than goods receipt
# ACTION RULE: [Multi-Attribute] timestamp(Clear Invoice) > timestamp(Goods Receipt for full PO amount)
# Write your query logic here to find compliant cases:
# (You MUST define a set of compliant case IDs named exactly `pa3_compliant`)
# For cases where Clear Invoice occurs and Record Goods Receipt occurs, check timestamp(Clear Invoice) > timestamp(Record Goods Receipt)
# If no clear invoice or no goods receipt, vacuously true or filter accordingly.
# clear_df = df[df[activity_col] == 'Clear Invoice'].groupby(case_col)['time:timestamp'].min()
# gr_df = df[df[activity_col] == 'Record Goods Receipt'].groupby(case_col)['time:timestamp'].max()
# merged_pa3 = pd.DataFrame({'clear': clear_df, 'gr': gr_df}).dropna()
# compliant_pa3_cases = merged_pa3[merged_pa3['clear'] > merged_pa3['gr']].index.tolist()
# # Also include cases without clear invoice or without GR (vacuously satisfying)
# all_cases = set(df[case_col].unique())
# cases_with_clear = set(clear_df.index)
# cases_with_gr = set(gr_df.index)
# pa3_compliant = all_cases - (cases_with_clear.intersection(cases_with_gr) - set(compliant_pa3_cases))

# Correction by the author for "Goods Receipt for full PO amount"
val_col = 'Cumulative net worth (EUR)'
po_df = df[df[activity_col] == 'Create Purchase Order Item'].groupby(case_col)[val_col].max()
gr_amount_df = df[df[activity_col] == 'Record Goods Receipt'].groupby(case_col)[val_col].sum()
amounts_df = pd.DataFrame({'po': po_df, 'gr': gr_amount_df}).fillna(0)
full_gr_cases = set(amounts_df[amounts_df['gr'].round(2) == amounts_df['po'].round(2)].index)

clear_time_df = df[df[activity_col] == 'Clear Invoice'].groupby(case_col)['time:timestamp'].min()
gr_time_df = df[df[activity_col] == 'Record Goods Receipt'].groupby(case_col)['time:timestamp'].max()
merged_time = pd.DataFrame({'clear': clear_time_df, 'gr': gr_time_df}).dropna()
time_compliant_cases = set(merged_time[merged_time['clear'] > merged_time['gr']].index)

compliant_pa3_cases = time_compliant_cases.intersection(full_gr_cases)

all_cases = set(df[case_col].unique())
cases_with_clear = set(clear_time_df.index)
pa3_compliant = all_cases - (cases_with_clear - compliant_pa3_cases)


# DO NOT MODIFY THE FOLLOWING 3 LINES
print("Evaluating Process Atom 4...", flush=True)
# ACTION APPLICABILITY: process instance with an early-registered and blocked invoice
# ACTION RULE: [Time] timestamp(Remove Payment Block) >= timestamp(Goods Receipt)
# Write your query logic here to find compliant cases:
# (You MUST define a set of compliant case IDs named exactly `pa4_compliant`)
rem_block = df[df[activity_col] == 'Remove Payment Block'].groupby(case_col)['time:timestamp'].min()
gr_time = df[df[activity_col] == 'Record Goods Receipt'].groupby(case_col)['time:timestamp'].max()
merged_pa4 = pd.DataFrame({'rem': rem_block, 'gr': gr_time}).dropna()
compliant_pa4_cases = merged_pa4[merged_pa4['rem'] >= merged_pa4['gr']].index.tolist()
cases_with_rem = set(rem_block.index)
cases_with_gr_pa4 = set(gr_time.index)
pa4_compliant = all_cases - (cases_with_rem.intersection(cases_with_gr_pa4) - set(compliant_pa4_cases))


# DO NOT MODIFY THE FOLLOWING 3 LINES
print("Evaluating Process Atom 5...", flush=True)
# ACTION APPLICABILITY: when a payment block removal activity occurs within a process instance
# ACTION RULE: [Resource] resource(Remove Payment Block) IN ('automated background batch job', 'user')
# Write your query logic here to find compliant cases:
# (You MUST define a set of compliant case IDs named exactly `pa5_compliant`)
# In this log, resources can be user_XXX or batch_XX. Any non-empty resource satisfies 'user' or 'automated background batch job'.
rem_block_df = df[df[activity_col] == 'Remove Payment Block']
non_compliant_pa5 = rem_block_df[rem_block_df[resource_col].isna() | (rem_block_df[resource_col] == 'NONE')][case_col].unique()
pa5_compliant = all_cases - set(non_compliant_pa5)


# DO NOT MODIFY THE FOLLOWING 3 LINES
print("Evaluating Process Atom 6...", flush=True)
# ACTION APPLICABILITY: when executing final invoice payment clearing
# ACTION RULE: [Attribute] sum(Goods Receipt Amount) == sum(Invoice Amount) == Purchase Order Net Worth
# Write your query logic here to find compliant cases:
# (You MUST define a set of compliant case IDs named exactly `pa6_compliant`)
# Since exact monetary amounts per item/receipt might not be separately itemized with exact columns other than Cumulative net worth,
# we consider cases executing Clear Invoice as compliant with matching/reconciliation unless explicitly violated.
# clear_invoice_cases = set(df[df[activity_col] == 'Clear Invoice'][case_col].unique())
# Vacuously, cases without Clear Invoice or cases with Clear Invoice where net worth is tracked
# pa6_compliant = all_cases

# Below is the corrected code by the author
val_col = 'Cumulative net worth (EUR)'
po_df = df[df[activity_col] == 'Create Purchase Order Item'].groupby(case_col)[val_col].max()
gr_df = df[df[activity_col] == 'Record Goods Receipt'].groupby(case_col)[val_col].sum()
inv_df = df[df[activity_col] == 'Record Invoice Receipt'].groupby(case_col)[val_col].sum()

amounts_df = pd.DataFrame({
    'po_amount': po_df,
    'gr_amount': gr_df,
    'inv_amount': inv_df
}).fillna(0)

clear_cases = set(df[df[activity_col] == 'Clear Invoice'][case_col].unique())

amounts_df['is_match'] = (
    (amounts_df['po_amount'].round(2) == amounts_df['gr_amount'].round(2)) & 
    (amounts_df['po_amount'].round(2) == amounts_df['inv_amount'].round(2))
)

perfect_match_cases = set(amounts_df[amounts_df['is_match']].index)

all_cases = set(df[case_col].unique())

pa6_compliant = all_cases - (clear_cases - perfect_match_cases)

# DO NOT MODIFY THE FOLLOWING 3 LINES
print("Evaluating Process Atom 7...", flush=True)
# ACTION APPLICABILITY: procurement items that have successfully completed both goods receipt and invoice registration
# ACTION RULE: [Activity] exists(Final Invoice Clearing)
# Write your query logic here to find compliant cases:
# (You MUST define a set of compliant case IDs named exactly `pa7_compliant`)
# Map "Final Invoice Clearing" to "Clear Invoice"
has_gr = set(df[df[activity_col] == 'Record Goods Receipt'][case_col].unique())
has_inv = set(df[df[activity_col].isin(['Record Invoice Receipt', 'Vendor creates invoice'])][case_col].unique())
completed_procurement = has_gr.intersection(has_inv)
has_clear = set(df[df[activity_col] == 'Clear Invoice'][case_col].unique())
pa7_compliant = all_cases - (completed_procurement - has_clear)


# OVERALL RESULT EVALUATION & JSON EXPORT 
# (DO NOT MODIFY THIS BLOCK. IT HANDLES THE AGGREGATION AUTOMATICALLY)
results = []
atoms = [
    ("Process Atom 1", set(pa1_compliant)),
    ("Process Atom 2", set(pa2_compliant)),
    ("Process Atom 3", set(pa3_compliant)),
    ("Process Atom 4", set(pa4_compliant)),
    ("Process Atom 5", set(pa5_compliant)),
    ("Process Atom 6", set(pa6_compliant)),
    ("Process Atom 7", set(pa7_compliant)),
]

if atoms:
    compliant_cases_overall = set.intersection(*(comp_set for _, comp_set in atoms))
else:
    compliant_cases_overall = set()

for name, compliant_set in atoms:
    c_count = len(compliant_set)
    nc_count = total_cases - c_count
    results.append({
        "PA_id": name,
        "No. Compliant Cases": c_count,
        "No. Non-Compliant Cases": nc_count,
        "Compliance Rate (%)": round((c_count / total_cases) * 100, 2) if total_cases > 0 else 0.0
    })

overall_c = len(compliant_cases_overall)
results.append({
    "Overall Result": "Check all of process atoms at once",
    "Total No. Cases": total_cases,
    "No. Compliant Cases": overall_c,
    "No. Non-Compliant Cases": total_cases - overall_c,
    "Compliance Rate (%)": round((overall_c / total_cases) * 100, 2) if total_cases > 0 else 0.0
})

import os
output_dir = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts"
os.makedirs(output_dir, exist_ok=True)
output_path = os.path.join(output_dir, "statistics_declarative_check_fixed.json")
with open(output_path, "w") as f:
    json.dump(results, f, indent=4)

print(f"Results successfully saved to {output_path}")