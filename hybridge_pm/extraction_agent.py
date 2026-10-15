from pydantic import BaseModel, Field
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from typing import Literal
from hybridge_pm.state import AgentState
from langchain_core.messages import SystemMessage, HumanMessage
from hybridge_pm.llm_config import llm
import json
from pathlib import Path

''' 
- Definition of action types and constraint focuses according to (Rafiei et al., 2026).
- Template of atomic decomposition according to (Kirchdorfer et al., 2026).
'''
class ProcessAtomContent(BaseModel):
    constraint_focus: Literal["[Activity]", "[Time]", "[Resource]", "[Attribute]", "[Multi-Attribute]"] = Field(
        description=(
            "Classify the focus of the constraint:\n"
            "- 'Activity': concrete activities and events.\n"
            "- 'Time': temporal attributes (e.g., timestamps, durations).\n"
            "- 'Resource': resource attributes (e.g., user roles, organizational units, machines, or agents).\n"
            "- 'Attribute': self-defined attributes (e.g., purchase order amount, country, document type)\n"
            "- 'Multi-Attribute': combine multiple behavioral and contextual fragments using Boolean logic AND, OR, and NOT to express multi-attribute requirements that jointly constrain behavior across time, data, and resources."
        )
    )

    applicability: str = Field(description="The scenario where this applies. (e.g., process, activity, role, organizational unit, business object, or precondition)")
    action: str = Field(description="The execution action or restriction rule and a semi-query description starting with its constraint focus (Example: [Time] timestamp(Clear Invoice) - timestamp(Record Goods Receipt) <= 60 days")
    purpose: str = Field(description="Your explanation as an AI agent of why this rule exists.")


class ProcessAtom(BaseModel):
    pa_action_type: Literal["[Ensure]", "[Avoid]", "[Minimize]", "[Maximize]"] = Field(
        description=(
            "Classify the action of the process atom:\n"
            "- 'Ensure': The pattern/command must occur.\n"
            "- 'Avoid': The pattern/command must not occur.\n"
            "- 'Minimize': The pattern/command should be minimized.\n"
            "- 'Maximize': The pattern/command should be maximized."
        )
    )
    
    name: str = Field(description="a short name for the desired process behavior starting with its action type (Example: [Ensure] 'Record Invoice Receipt' occurs before 'Clear Invoice')")
    source_snippet: str = Field(description="Extract exactly the first 3 words and the last 3 words of the relevant text part for the extracted process atom, separated by '...' (Example: '3-way matching, invoice ... of the item)'")
    content: ProcessAtomContent

# 
class ExtractionResult(BaseModel):
    atoms: list[ProcessAtom]

def load_document(file_path: str) -> str:
    """
    Load the content of a document from a given file path.
    
    Args:
        file_path (str): The path to the document file (.pdf or .txt).
        
    Returns:
        str: The content of the document as a string.
        
    Raises:
        ValueError: If the file extension is not .pdf or .txt.
    """
    if file_path.lower().endswith(".pdf") or file_path.lower().endswith(".txt"):
        if file_path.lower().endswith(".pdf"):
            loader = PyPDFLoader(file_path)
        else:
            loader = TextLoader(file_path)
        docs = loader.load()
        return "\n".join([doc.page_content for doc in docs])
    else:
        raise ValueError("Please provide a valid .pdf or .txt file.")

# AI answers only in the JSON format of the Pydantic schema ExtractionResult
structured_output = llm.with_structured_output(ExtractionResult)

def extract_agent(state: AgentState):
    print("Extract Agent works now...")

    role = SystemMessage(content=""" 
    You are an elite Business Process Management (BPM) and Process Mining expert. 
    Your task is to analyze the provided standard operating procedure (SOP) text and extract declarative constraints known as 'Process Atoms', smallest meaningful units of enterprise behavior.
    
    Strictly follow the requested JSON schema. Map the business logic into the correct categories.
    """)

    # Input
    data = HumanMessage(content=f"Here is the SOP info: {state['prompt']}")

    answer = structured_output.invoke([role, data])

    # Numerate and save the extracted process atoms to a JSON file
    # From pydantic object to dict for edit
    data_dict = answer.model_dump()
    json_list = []

    print(f"Extract Agent has found {len(data_dict['atoms'])} Process Atoms.")

    if "atoms" in data_dict and len(data_dict["atoms"]) > 0:
        for i, atom in enumerate(data_dict["atoms"], 1):
            numerated_atom = {
                "PA_id": f"Process Atom {i}",
                **atom
            }
            json_list.append(numerated_atom)
    else:
        print("No process atoms were extracted from the document.")

    target_path = Path(__file__).parent.parent / "data" / "output" / "artifacts"
    # Create the target directory if it doesn't exist
    target_path.mkdir(parents=True, exist_ok=True)

    json_file_name = "extracted_process_atoms.json"

    final_file_path = target_path / json_file_name

    with open(final_file_path, "w", encoding="utf-8") as f:
        json.dump(json_list, f, indent=4, ensure_ascii=False)

    print(f"✅ Extracted process atoms saved to {final_file_path}")

    json_string_result = json.dumps(json_list, indent=4, ensure_ascii=False)

    return {"ai_answer": "Extract Agent processed: " + json_string_result}




if __name__ == "__main__":
    file_path = r"C:\Users\USER\Downloads\HyBridgePM\data\input\sop.txt" # Replace with your document path

    try:
        document_content = load_document(file_path)
        extract_agent({
            "prompt": document_content,
            "ai_answer": ""
        })

    except FileNotFoundError:
        print(f"File not found: {file_path}. Please check the path and try again.")