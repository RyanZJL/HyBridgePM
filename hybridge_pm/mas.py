from hybridge_pm.state import AgentState
from hybridge_pm.extraction_agent import extract_agent
from hybridge_pm.coding_agent import coding_agent
from hybridge_pm.insight_agent import insight_agent
from langgraph.graph import StateGraph, START, END

# Work flow
workflow = StateGraph(AgentState)
workflow.add_node("Extract Agent", extract_agent)
workflow.add_edge(START, "Extract Agent")
workflow.add_node("Coding Agent", coding_agent)
workflow.add_edge("Extract Agent", "Coding Agent")
workflow.add_node("Insight Agent", insight_agent)
workflow.add_edge("Coding Agent", "Insight Agent")
workflow.add_edge("Insight Agent", END)
app = workflow.compile()



# Start MAS with real document
if __name__ == "__main__":
    print("Start MAS...\n")

    result = app.invoke({
        "prompt": "",
        "ai_answer": ""
    })

    print("\n Result from MAS with real document:")
    print(result["ai_answer"])


