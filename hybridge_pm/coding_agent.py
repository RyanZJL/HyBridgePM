import re
import os
import subprocess
import json
import sys
from pathlib import Path

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage

from hybridge_pm.state import AgentState
from hybridge_pm.llm_config import llm

def coding_agent(state: AgentState):
    print("Step 4: Start Coding Agent (🤖AI Component)...\n")

    # Output route
    output_dir_artifacts = state.get("output_artifacts")
    output_json_path = os.path.join(output_dir_artifacts, "statistics_declarative_check.json")

    # Use only the keys in response for template
    prompt_template = ChatPromptTemplate.from_messages([
        ("system", f""" 
        You are an elite Process Mining Python Developer.
        Write a Python script using `pm4py` and `pandas` for query an event log upon according to the given process atoms.\n 
        
        Critical instructions for the script generation:
        1. The script MUST accept the event log file path from the command line using `sys.argv[1]`.\n 
        2. Read the XES file using `pm4py.read_xes(sys.argv[1])` and convert it to a dataframe.\n
        3. The attributes in the given process atoms can be phrased differently. FIND OUT and USE the correct attribute names in `column_names_types`, `unique_activities` and information in the given schema to generate query code for event log.\n{{schema_prompt}}\n
        4. Return ONLY the complete, executable Python code wrapped in ```python ... ```.
        5. When running the script against the event log, it must deliver a conformance result in a list of JSON and save it in `{output_json_path}` 
           For the output format, besides copying all the information from the given process atoms,
           ADD the following new keys directly to the end of the each process atom with the correspondent function:
           `No. Compliant Cases`,
           `No. Non-Compliant Cases`,
           `Compliance Rate (%)`. 
           Besides the result of each Process Atom, after that is the result of applying all of the process atoms at once by using the following keys:
           `Overall Result` with its value "Check all of process atoms at once" , 
           `Total No. Cases` , 
           `No. Compliant Cases`, 
           `No. Non-Compliant Cases`
           `Compliance Rate (%)`. 
        6. STRICT NO-MOCKING POLICY: You are strictly FORBIDDEN from using mock logic or hardcoded probabilities (e.g., `int(total_cases * 0.85)`). You MUST NOT fake the results.
        """),
        ("human", "Implement the logic for these process atoms in Python script: {atom_prompt}")
    ])

    coding_chain = prompt_template | llm

    schema_text = state.get("schema_text", "")
    atom_text = state.get("process_atom_text", "")

    response = coding_chain.invoke({
        "schema_prompt": schema_text,
        "atom_prompt": atom_text
    })

    # transform reponse into text
    text_content = response.content

    if isinstance(text_content, list):
        text_content = "".join([item.get("text", "") if isinstance(item, dict) else str(item) for item in text_content])
    elif not isinstance(text_content, str):
        text_content = str(text_content)

    # separate code from the text
    code_block = re.search(r"```python(.*?)```", text_content, re.DOTALL)
    pure_code = code_block.group(1).strip() if code_block else text_content.strip()

    # save the code with Path module for the writing function
    output_dir_results = state.get("output_results")
    output_py_path = Path(output_dir_results) / "declarative_query_code.py"
    output_py_path.write_text(pure_code, encoding="utf-8")

    print(f"The code is generated and successfully saved at {output_py_path}\n")

    return state

def coding_agent_test(state: AgentState):
    print("Step 5: Start testing the generated code from Coding Agent against the small event log...\n")

    # code path
    code_dir = state.get("output_results")
    code_path = os.path.join(code_dir, "declarative_query_code.py")

    test_event_log_path = state.get("test_event_log")
    current_round = state.get("attempts", 0) + 1

    try:
        result = subprocess.run(
            ["python", code_path, test_event_log_path],
            capture_output=True, text=True, check=True
        )
        print("The test is finished successfully without error!\n")
        return {"is_successful": True, "attempts": current_round}

    except subprocess.CalledProcessError as e:
        print("There are bugs! Coding agent will read them.\n")
        error_message = f"The following errors are found in the code:{e.stderr} \nPlease fix the code."
        return {"coding_message": [HumanMessage(content=error_message)], "is_successful": False, "attempts": current_round}

def check_test_success(state: AgentState) -> str:
    if state["is_successful"]:
        return "success"
    elif state.get("attempts", 0) >= 3:
        print("Maximal attempts reach. Program ends")
        return "end"
    else:
        return "fail"

def coding_agent_query(state:AgentState):
    print("Step 6: Start Declarative Conformance Check against the event log of unhappy-path cases with the code from Coding Agent...\n")

    unhappy_path_event_log = state.get("unhappy_path_event_log")
    # code path
    code_dir = state.get("output_results")
    code_path = os.path.join(code_dir, "declarative_query_code.py")

    try:
        subprocess.run(
            ["python", code_path, unhappy_path_event_log],
            capture_output=True, text=True, check=True
        )
    except subprocess.CalledProcessError as e:
        sys.exit(f"Running the generated code failed\nError message: {e.stderr}")

    output_dir_artifacts = state.get("output_artifacts")
    output_json_path = os.path.join(output_dir_artifacts, "statistics_declarative_check.json")

    with open(output_json_path, "r", encoding="utf-8") as f:
        statistics_text = f.read()

    # Aligning and standardize the JSON format for the next step:
    try:
        parsed_data = json.loads(statistics_text)

    except json.JSONDecodeError:
        sys.exit("The file is not JSON format! The pipeline ends")

    normalized_list = parsed_data if isinstance(parsed_data, list) else []
    
    # if it is wrapped with dict
    if isinstance(parsed_data, dict):
        # find out the list of process atoms
        for key, value in parsed_data.items():
            if isinstance(value, list):
                normalized_list.extend(value)
                
            # correct it when overall result is in the false place
            elif isinstance(value, dict) and ("Overall Result" in value or "Total of Cases" in value):
                normalized_list.append(value)

    # Add the details of process atoms if they are fogotten           
    original_atoms_text = state.get("process_atom_text", "[]")

    try:
        original_atoms = json.loads(original_atoms_text)
        
        original_dict = {
            atom["PA_id"]: atom 
            for atom in original_atoms 
            if isinstance(atom, dict) and "PA_id" in atom
        }
        
        # check the result from extraction agent
        for i, item in enumerate(normalized_list):
            if isinstance(item, dict) and "PA_id" in item and item["PA_id"] in original_dict:
                original_atom = original_dict[item["PA_id"]]
                # ** build original data + calculated results
                normalized_list[i] = {**original_atom, **item}
                    
    except json.JSONDecodeError:
            sys.exit("Failed to read the extracted process atoms! The pipeline ends")

    with open(output_json_path, "w", encoding="utf-8") as f:
            json.dump(normalized_list, f, indent=4, ensure_ascii=False)

    statistics_text = json.dumps(normalized_list, indent=4, ensure_ascii=False)

    print("The declarative check with rules of Process Atom is finished! The statistics will be analyzed by Insight Agent.\n")

    return {
        "dec_statistics_text": statistics_text,
        # free memory
        "process_atom_text": "",
        "schema_text": "",
        "test_event_log": "",
        "unhappy_path_event_log": ""
    }
    
# Self-test
if __name__ == "__main__":
    # Replace your input file for test evet log & unhappy path event log here:
    test_event_log_path = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts\test_event_log.xes"
    unhappy_log_path = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts\non_happy_path_event_log.xes"
    # Replace your output folder for statistics of declarative check here:
    output_dir_artifacts = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts"
    # Replace your output folder for query code here:
    output_dir_results = r"C:\Users\USER\Downloads\HyBridgePM\data\output\results"
    os.makedirs(output_dir_artifacts, exist_ok=True)
    os.makedirs(output_dir_results, exist_ok=True)

    # Replace text of your schema here:
    schema_text = """
    {
        "column_names_types": {
            "User": "str",
            "org:resource": "str",
            "concept:name": "str",
            "Cumulative net worth (EUR)": "float64",
            "time:timestamp": "datetime64[us, UTC]",
            "case:Spend area text": "str",
            "case:Company": "str",
            "case:Document Type": "str",
            "case:Sub spend area text": "str",
            "case:Purchasing Document": "str",
            "case:Purch. Doc. Category name": "str",
            "case:Vendor": "str",
            "case:Item Type": "str",
            "case:Item Category": "str",
            "case:Spend classification text": "str",
            "case:Source": "str",
            "case:Name": "str",
            "case:GR-Based Inv. Verif.": "bool",
            "case:Item": "str",
            "case:concept:name": "str",
            "case:Goods Receipt": "bool"
        },
        "time_format": "pandas timestamp / ISO (2018-01-02 12:53:00+00:00)",
        "case_id_column": "case:concept:name",
        "activity_column": "concept:name",
        "timestamp_column": "time:timestamp",
        "total_cases": 2228,
        "total_events": 31411,
        "unique_activities": [
            "Create Purchase Order Item",
            "Vendor creates invoice",
            "Record Goods Receipt",
            "Record Invoice Receipt",
            "Clear Invoice",
            "Record Service Entry Sheet",
            "SRM: Transfer Failed (E.Sys.)",
            "Cancel Goods Receipt",
            "Vendor creates debit memo",
            "Cancel Invoice Receipt",
            "Change Delivery Indicator",
            "Remove Payment Block",
            "SRM: Deleted",
            "Change Price",
            "Delete Purchase Order Item",
            "SRM: Transaction Completed",
            "Change Quantity",
            "Change Final Invoice Indicator",
            "SRM: Incomplete",
            "SRM: Held",
            "Receive Order Confirmation",
            "Cancel Subsequent Invoice",
            "Reactivate Purchase Order Item",
            "Update Order Confirmation",
            "Block Purchase Order Item",
            "Change Approval for Purchase Order",
            "Release Purchase Order",
            "Record Subsequent Invoice",
            "Set Payment Block",
            "Create Purchase Requisition Item",
            "Change Storage Location"
        ],
        "unique_resources": [
            "batch_00",
            "user_000",
            "NONE",
            "user_001",
        ]
    }
    """
    # Replace text of your process atoms here:
    process_atom_text = """
    [
        {
            "PA_id": "Process Atom 1",
            "pa_action_type": "[Ensure]",
            "name": "[Ensure] Record Invoice Receipt occurs before Record Goods Receipt when GR-Based IV is false",
            "source_snippet": "If invoice needs ... Record Goods Receipt)",
            "content": {
                "constraint_focus": "[Activity]",
                "applicability": "When GR-Based IV is set as false and Goods Receipt is set as true",
                "action": "[Activity] order(Record Invoice Receipt) < order(Record Goods Receipt)",
                "purpose": "Ensures the system allows recording the invoice prior to goods receipt under specific configurations."
            }
        },
        {
            "PA_id": "Process Atom 2",
            "pa_action_type": "[Ensure]",
            "name": "[Ensure] Remove Payment Block occurs before Clear Invoice",
            "source_snippet": "However, before the ... Payment Block)",
            "content": {
                "constraint_focus": "[Activity]",
                "applicability": "Invoice clearance process",
                "action": "[Activity] order(Remove Payment Block) < order(Clear Invoice)",
                "purpose": "Ensures that financial liability is not settled while a payment block is active."
            }
        },
        {
            "PA_id": "Process Atom 3",
            "pa_action_type": "[Ensure]",
            "name": "[Ensure] Remove Payment Block is executed by batch_00 or user_",
            "source_snippet": "removed automatically by ... by the colleagues",
            "content": {
                "constraint_focus": "[Resource]",
                "applicability": "Payment block removal step",
                "action": "[Resource] resource(Remove Payment Block) == 'batch_00' OR resource(Remove Payment Block) starts_with 'user_'",
                "purpose": "Guarantees proper authorization or system automation for removing payment blocks."
            }
        },
        {
            "PA_id": "Process Atom 4",
            "pa_action_type": "[Ensure]",
            "name": "[Ensure] Cumulative net worth matches purchase order and invoice values before Clear Invoice",
            "source_snippet": "The invoices can ... recorded invoices' value.",
            "content": {
                "constraint_focus": "[Attribute]",
                "applicability": "Invoice clearance verification",
                "action": "[Attribute] value(Cumulative net worth (EUR), Clear Invoice) == value(Cumulative net worth (EUR), Create Purchase Order Item)",
                "purpose": "Ensures financial reconciliation and 3-way matching before payment clearance."
            }
        }
    ]
    """

    mock_state = {
        "test_event_log": test_event_log_path,
        "unhappy_path_event_log": unhappy_log_path,
        "process_atom_text": process_atom_text,
        "schema_text": schema_text,
        "output_artifacts": output_dir_artifacts,
        "output_results": output_dir_results
    }

    from langgraph.graph import StateGraph, START, END

    workflow = StateGraph(AgentState)
    workflow.add_node("Coding Agent", coding_agent)
    workflow.add_node("Coding Agent_Test", coding_agent_test)
    workflow.add_node("Coding Agent_Query", coding_agent_query)

    workflow.add_edge(START, "Coding Agent")
    workflow.add_edge("Coding Agent", "Coding Agent_Test")
    workflow.add_conditional_edges("Coding Agent_Test", check_test_success, {
        "success": "Coding Agent_Query",
        "end": END,
        "fail": "Coding Agent"
    })
    workflow.add_edge("Coding Agent_Query", END)

    app = workflow.compile()

    print("Start Self-test of Coding Cgent now...")

    # recursion limit counts when it enters into a node.
    for output in app.stream(mock_state, {"recursion_limit": 6}):
        for node_name, state_update in output.items():
            print(f"\n[The executed node]: {node_name}")
            print(f"\n[State Update]: {state_update}")
    print("The test ends.")


