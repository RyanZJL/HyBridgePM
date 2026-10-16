from langchain_community.document_loaders import PyPDFLoader, TextLoader


def load_sop(file_path: str) -> str:
    """
    Load the content of a SOP from a given file path.
    
    Args:
        file_path (str): The path to the SOP file (.pdf or .txt).
        
    Returns:
        str: The content of the SOP as a string.
        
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


if __name__ == "__main__":

    sop_path = r"C:\Users\USER\Downloads\HyBridgePM\data\input\sop.txt" # Replace with your SOP path
    from hybridge_pm.mas import app
    try:
        print(f"Loading SOP from: {sop_path}")
        sop_content = load_sop(sop_path)

        print("Start MAS...\n")

        result = app.invoke({
            "prompt": sop_content,
            "ai_answer": ""
        })
        
        print("\n Result from MAS with real document:")
        print(result["ai_answer"])

    except FileNotFoundError:
        print(f"File not found: {sop_path}. Please check the path and try again.")