from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.rate_limiters import InMemoryRateLimiter

# read .env
load_dotenv()

# Max RPM = 3, so max RPS = 0.05
rate_limiter = InMemoryRateLimiter(requests_per_second=0.05)

# Use Gemini AI, retry once if fails, and rate limit to avoid exceeding the quota
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    rate_limiter=rate_limiter, 
    max_retries=1,
)

# Read SOP input
sop_text = """
# Standard Operating Procedure (SOP): Corporate Procurement & Invoice Processing Policy
Organization: Global Enterprise Procurement Division
Scope: Purchase Order Handling - 3-way matching, invoice before goods receipt.

1. Purpose and Applicability
This procedure governs standard purchasing operations, procurement order creation, goods receipt inspection, invoice registration, and payment clearance across all company subsidiaries and purchasing documents.

2. Handling
If invoice needs to be recorded (Record Invoice Receipt) before the goods are received (Record Goods Receipt), make sure GR-Based IV (case:GR-Based Inv. Verif.) set as false, and good receipt (case:Goods Receipt) set as true, so that the invoice can be successfully recoded into the system.

However, before the invoice is cleared (Clear Invoice), its payment block needs to be removed (Remove Payment Block). The block can be removed automatically by the system (in which you see batch_00 in the system) or by the colleagues (user_).

The invoices can only be cleared, when the total goods' value (Cumulative net worth (EUR)) match the value at creation of the item(Create Purchase Order Item) as well as the total recorded invoices' value. Be careful there's only one purchase order per case, while it's possible to have more invoices and the same number of the goods receipts for this purchase order occasionally.
"""

# ! State with TypedDict as contract
class AgentState(TypedDict):
    prompt: str
    ai_answer: str

def extract_agent(state: AgentState):
    print("Extract Agent works now...")

    role = SystemMessage(content=""" 
    You are an elite Business Process Management (BPM) and Process Mining expert. 
    Your task is to analyze the provided standard operating procedure (SOP) text and extract declarative constraints known as 'Process Atoms', smallest meaningful units of enterprise behavior.
    """)

    # Input
    data = HumanMessage(content=f"Here is the SOP info: {state['prompt']}")

    answer = llm.invoke([role, data])

    raw_content = answer.content
    if isinstance(raw_content, list):
        if isinstance(raw_content[0], dict) and "text" in raw_content[0]:   
            final_text = raw_content[0]["text"]
        else:
            final_text = str(raw_content)
    else:
        final_text = str(raw_content)

    return {"ai_answer": "Extract Agent processed: " + final_text}

def coding_agent(state: AgentState):
    print("Coding Agent works now...")

    return {"ai_answer": "Coding Agent processed: " + state["ai_answer"]}

def insight_agent(state: AgentState):
    print("Insight Agent works now...")

    return {"ai_answer": "Insight Agent processed: " + state["ai_answer"]}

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
    # Start MAS
    print("Start MAS...\n")

    result = app.invoke({
        "prompt": sop_text,
        "ai_answer": ""
    })

    print("\n Result from MAS with real document:")
    print(result["ai_answer"])


