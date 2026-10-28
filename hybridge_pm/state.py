from typing import TypedDict, Annotated, NotRequired
from langgraph.graph.message import add_messages
# ! State with TypedDict as contract
class AgentState(TypedDict):
    prompt: str
    ai_answer: str
    schema_text: NotRequired[str]
    coding_message: NotRequired[Annotated[list, add_messages]]
    generated_code: NotRequired[str]
    is_successful: NotRequired[bool]
    attempts: NotRequired[int]
    imp_statistics_text: NotRequired[str]
    dec_statistics_text: NotRequired[str]
