from langgraph.graph import StateGraph, START, END

from hybridge_pm.state import AgentState
from hybridge_pm.imperative_conformance_engine import imperative_check
from hybridge_pm.schema_test_log_extractor import extract_schema_and_test_log
from hybridge_pm.extraction_agent import extraction_agent
from hybridge_pm.coding_agent import coding_agent
from hybridge_pm.coding_agent import coding_agent_test
from hybridge_pm.coding_agent import check_test_success
from hybridge_pm.coding_agent import coding_agent_query
from hybridge_pm.insight_agent import insight_agent
from hybridge_pm.insight_agent import insight_agent_report


# Work flow
workflow = StateGraph(AgentState)
workflow.add_node("Imperative Conformance Check", imperative_check)
workflow.add_node("Schema & Test Log Extraction", extract_schema_and_test_log)
workflow.add_node("Extraction Agent", extraction_agent)
workflow.add_node("Coding Agent", coding_agent)
workflow.add_node("Coding Agent_Test", coding_agent_test)
workflow.add_node("Coding Agent_Query", coding_agent_query)
workflow.add_node("Insight Agent", insight_agent)
workflow.add_node("Insight Agent_Report", insight_agent_report)

workflow.add_edge(START, "Imperative Conformance Check")
workflow.add_edge("Imperative Conformance Check", "Schema & Test Log Extraction")
workflow.add_edge("Schema & Test Log Extraction", "Extraction Agent")
workflow.add_edge("Extraction Agent", "Coding Agent")
workflow.add_edge("Coding Agent", "Coding Agent_Test")
workflow.add_conditional_edges("Coding Agent_Test", check_test_success, {
    "success": "Coding Agent_Query",
    "end": END,
    "fail": "Coding Agent"
})
workflow.add_edge("Coding Agent_Query", "Insight Agent")
workflow.add_edge("Insight Agent", "Insight Agent_Report")
workflow.add_edge("Insight Agent_Report", END)
app = workflow.compile()



# Start MAS without document
if __name__ == "__main__":
    print("Start HyBridgePM pipeline...\n")

    result = app.invoke({
        "prompt": "",
        "ai_answer": ""
    })

    print("\n Result from MAS without document:")
    print(result["ai_answer"])


