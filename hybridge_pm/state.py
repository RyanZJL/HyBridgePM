from typing import TypedDict
# ! State with TypedDict as contract
class AgentState(TypedDict):
    prompt: str
    ai_answer: str