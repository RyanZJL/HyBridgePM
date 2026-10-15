
from hybridge_pm.state import AgentState

def insight_agent(state: AgentState):
    print("Insight Agent works now...")

    return {"ai_answer": "Insight Agent processed: " + state["ai_answer"]}
