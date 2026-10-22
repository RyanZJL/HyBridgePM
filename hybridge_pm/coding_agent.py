from hybridge_pm.state import AgentState
from langchain_core.prompts import ChatPromptTemplate
from hybridge_pm.llm_config import llm
import re
from pathlib import Path
import subprocess
from langchain_core.messages import HumanMessage
import json

schema_path = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts\schema.json"
test_event_log_path = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts\test_event_log.xes"
full_event_log_path = r"C:\Users\USER\Downloads\HyBridgePM\data\input\event_log.xes"
code_path = r"C:\Users\USER\Downloads\HyBridgePM\data\output\results\declarative_query_code.py"
statistics_path = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts\statistics_declarative_check.json"

def coding_agent(state: AgentState):
    print("Coding Agent works now...")

    # Use only the keys in response for template
    prompt_template = ChatPromptTemplate.from_messages([
        ("system", f""" 
        You are an elite Process Mining Python Developer.
        Write a Python script using `pm4py` and `pandas` for query an event log upon according to the given process atoms.\n 
        
        Critical instructions for the script generation:
        1. The script MUST accept the event log file path from the command line using `sys.argv[1]`.\n 
        2. Read the XES file using `pm4py.read_xes(sys.argv[1])` and convert it to a dataframe.\n
        3. Use ONLY the attributes (the exact column names) and information in the given schema to generate query code for event log.\n{{schema_prompt}}\n
        4. Return ONLY the complete, executable Python code wrapped in ```python ... ```.
        5. When running the script against the event log, it must deliver a conformance result in JSON and save it in `{statistics_path}` The format of the result copies the given process atoms but adds folliwing new keys directly to the end of each Process Atom with the correspondent function:
            `Compliant Cases`, 
            `Non-Compliant Cases`
            `Compliance Rate (%)`. 
            Besides the result of each Process Atom, after that is the result of applying all of the process atoms at once by using the following keys:
            `Overall Result` with its value "Check all of process atoms at once" , 
            `Total of Cases` , 
            `Compliant Cases`, 
            `Non-Compliant Cases`
            `Compliance Rate (%)`. 
        """),
        ("human", "Implement the logic for these process atoms in Python script: {atom_prompt}")
    ])

    coding_chain = prompt_template | llm

    schema_text = state.get("schema_text", "")
    atom_text = state.get("ai_answer", "")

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

    # save the code
    target_path = Path(__file__).parent.parent / "data" / "output" / "results"

    target_path.mkdir(parents=True, exist_ok=True)

    code_file_name = "declarative_query_code.py"

    final_file_path = target_path / code_file_name

    final_file_path.write_text(pure_code, encoding="utf-8")

    print(f"The code is successfully saved at {final_file_path}")

    coding_result = "The Code is generated and saved!"

    return {"ai_answer": "Coding Agent processed: " + coding_result}

def coding_agent_test(state: AgentState):
    print("\nTesting part begins.")

    current_round = state.get("attempts", 0) + 1

    try:
        result = subprocess.run(
            ["python", code_path, test_event_log_path],
            capture_output=True, text=True, check=True
        )
        print("Test is successful! without error")
        print("\nTerminal output from the test: \n" + result.stdout)
        return {"is_successful": True, "attempts": current_round}

    except subprocess.CalledProcessError as e:
        print("There are bugs! Coding agent will read them.")
        error_message = f"The following errors are found in the code:{e.stderr} \nPlease fix the code."
        return {"coding_message": [HumanMessage(content=error_message)], "is_successful": False}

def check_test_success(state: AgentState) -> str:
    if state["is_successful"]:
        print("Running declarative conformance check against the original event log...")
        subprocess.run(
            ["python", code_path, full_event_log_path],
            capture_output=True, text=True, check=True
        )
        return "success"
    elif state.get("attempts", 0) >= 2:
        print("Maximal attempts reach. Program ends")
        return "end"
    else:
        return "fail"

def coding_agent_query(state:AgentState):
    with open(statistics_path, "r", encoding="utf-8") as f:
        statistics_text = f.read()
    return {"ai_answer": "[Coding Agent processed] Here is the statistics of declarative conformance check against process atoms:\n" + statistics_text}

if __name__ == "__main__":
    schema_content = """
    {
    "column_names": [
        "User",
        "org:resource",
        "concept:name",
        "Cumulative net worth (EUR)",
        "time:timestamp",
        "case:Spend area text",
        "case:Company",
        "case:Document Type",
        "case:Sub spend area text",
        "case:Purchasing Document",
        "case:Purch. Doc. Category name",
        "case:Vendor",
        "case:Item Type",
        "case:Item Category",
        "case:Spend classification text",
        "case:Source",
        "case:Name",
        "case:GR-Based Inv. Verif.",
        "case:Item",
        "case:concept:name",
        "case:Goods Receipt"
    ],
    "data_types": {
        "User": "str",
        "org:resource": "str",
        "concept:name": "str",
        "Cumulative net worth (EUR)": "float64",
        "time:timestamp": "datetime64[us, UTC]",
        "case:Spend area text": "str",
        "case:Company": "str",
        "case:Document Type": "str",
        "case:Sub spend area text": "str",
        "case:Purchasing Document": "int64",
        "case:Purch. Doc. Category name": "str",
        "case:Vendor": "str",
        "case:Item Type": "str",
        "case:Item Category": "str",
        "case:Spend classification text": "str",
        "case:Source": "str",
        "case:Name": "str",
        "case:GR-Based Inv. Verif.": "bool",
        "case:Item": "int64",
        "case:concept:name": "str",
        "case:Goods Receipt": "bool"
    },
    "time_format": "pandas timestamp / ISO (2018-01-02 12:53:00+00:00)",
    "case_id_column": "case:concept:name",
    "activity_column": "concept:name",
    "timestamp_column": "time:timestamp",
    "total_cases": 20,
    "total_events": 637,
    "unique_activities": [
        "SRM: Created",
        "SRM: Complete",
        "SRM: Awaiting Approval",
        "SRM: Document Completed",
        "SRM: In Transfer to Execution Syst.",
        "SRM: Ordered",
        "SRM: Change was Transmitted",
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
        "Change Price"
    ],
    "unique_resources": [
        "batch_00",
        "user_000",
        "NONE",
        "user_001",
        "user_002",
        "user_004",
        "user_005",
        "user_003",
        "user_006",
        "user_007",
        "user_008",
        "user_011",
        "user_009",
        "user_010",
        "user_012",
        "user_013",
        "user_014",
        "user_015",
        "user_018",
        "user_016",
        "user_019",
        "user_017"
    ]
    }

    """
    process_atom_content = """
    [
        {
            "PA_id": "Process Atom 1",
            "pa_action_type": "[Ensure]",
            "name": "[Ensure] Remove Payment Block occurs before Clear Invoice",
            "source_snippet": "before the invoice...Remove Payment Block)",
            "content": {
                "constraint_focus": "[Activity]",
                "applicability": "Invoice clearing process",
                "action": "[Activity] execute 'Remove Payment Block' before 'Clear Invoice'",
                "purpose": "To ensure compliance and authorization controls are met before funds are disbursed."
            }
        },
        {
            "PA_id": "Process Atom 2",
            "pa_action_type": "[Ensure]",
            "name": "[Ensure] Match Total Goods Value with Purchase Order Item",
            "source_snippet": "when the total...Purchase Order Item)",
            "content": {
                "constraint_focus": "[Attribute]",
                "applicability": "Invoice clearance verification",
                "action": "[Attribute] Cumulative net worth (EUR) at 'Clear Invoice' must equal the value at 'Create Purchase Order Item'",
                "purpose": "To prevent overpayment and ensure financial accuracy through 3-way matching principles."
            }
        }
    ]
    """

    mock_state = {
        "prompt": "Use ONLY the attributes and information in this schema to generate query code for event log.\n" + schema_content,
        "ai_answer": "",
        "schema_text": "Implement the logic for these Process Atoms: \n" + process_atom_content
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

    print("Test coding agent now...")

    for output in app.stream(mock_state, {"recursion limit": 3}):
        for node_name, state_update in output.items():
            print(f"\n[The executed node]: {node_name}")
            print(f"\n[State Update]: {state_update}")
    print("The test ends.")


