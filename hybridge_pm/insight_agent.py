import base64
import textwrap
import io
import json
import re
import os

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.enums import TA_CENTER, TA_LEFT

from hybridge_pm.state import AgentState
from hybridge_pm.llm_config import llm

def insight_agent(state: AgentState):
    print("Step 7: Start Insight Agent (🤖AI Component)...\n")

    # Use only the keys in response for template
    prompt_template = ChatPromptTemplate.from_messages([
        ("system", f""" 
        You are an elite Process Mining Analyst.
        Write a comprehensive Markdown report after reading the both statistics of imperative and declarative conformance checks. \n
        
        **Input Context:**
        1. Statistics of Imperative Conformance Check: It's the result of an alignment-based conformance check on the event log. It shows how many cases follow the happy-path (fitness 1.0) compared to the BPMN diagram.
        2. Statistics of Declarative Conformance Check: All of the non-happy-path cases (fitness < 1.0) were further checked against the declarative constraints (Process atoms).

        **Output Requirements:**
        1. You MUST output ONLY valid Markdown text. Do NOT wrap the output in ```markdown or ``` tags.
        2. You MUST strictly follow the 5 sections below.

        **Required Report Structure:**
        # HyBridgePM Process Compliance and Optimization Insights Report

        ## 1. Executive Summary
        (Write a 3-5 sentence high-level summary based on the total cases and the overall declarative compliance rate.)

        ## 2. Compliance Dashboard
        (Write a brief introduction to the data, then you MUST insert exactly this placeholder on its own line:)
        [INSERT_CHARTS_HERE]

        ## 3. Deep Analysis of Process Atoms and Risk Assessment
        (Analyze the specific Process Atoms that failed. What are the business risks of these specific constraint violations?)

        ## 4. Feedbacks and Advice for Process Enhancement
        (Provide actionable recommendations to fix these compliance issues, considering both system automation and process redesign.)

        ## 5. Extracted Process Atoms
        (Write a brief introduction to the format of the process atom, then you MUST insert exactly this placeholder on its own line:)
        [INSERT_PROCESS_ATOMS_HERE]
        """),
        ("human", """
        Implement the rules and make the valid Markdown text upon the given inputs: \n
        Statistics of imperative conformance check: {imp_prompt} \n
        Statistics of declarative conformance check: {dec_prompt} \n
        """)
    ])

    insight_chain = prompt_template | llm | StrOutputParser() # transform into str

    imp_statistics_text = state.get("imp_statistics_text", "")
    dec_statistics_text = state.get("dec_statistics_text", "")

    response = insight_chain.invoke({
        "imp_prompt": imp_statistics_text,
        "dec_prompt": dec_statistics_text
    })

    return {"report_text": response}


# create & return pie chart in base64
def create_pie_chart_base64(val1, val2, label1, label2, title):
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.pie([val1, val2],
           labels=[f'{label1}\n({val1})', f'{label2}\n({val2})'],
           autopct='%1.1f%%', # percentage
           colors=['#4CAF50', '#F44336'],
           startangle=90,
           textprops={'fontsize': 10})

    # join the separated title when it's longer then 40
    wrapped_title = "\n".join(textwrap.wrap(title, width=40))
    ax.set_title(wrapped_title, fontsize=12, fontweight='bold', pad=20)

    # 
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png', bbox_inches='tight')
    buffer.seek(0) # read from the beginning
    image_base64 = base64.b64encode(buffer.read()).decode('utf-8')
    plt.close() # release memory
    return image_base64

def export_to_pdf(md_content, target_path):
    os.makedirs(os.path.dirname(target_path), exist_ok=True)

    # initialze pdf document
    doc = SimpleDocTemplate(target_path, pagesize=A4,
                            rightMargin=40, leftMargin=40,
                            topMargin=40, bottomMargin=40)

    # Built-in font
    styles = getSampleStyleSheet()

    style_h1 = ParagraphStyle('Title1', parent=styles['Heading1'], fontSize=20, spaceAfter=20, textColor='#2C3E50')
    style_h2 = ParagraphStyle('Title2', parent=styles['Heading2'], fontSize=16, spaceAfter=15, spaceBefore=15, textColor='#34495E')
    style_h3 = ParagraphStyle('Title3', parent=styles['Heading3'], fontSize=14, spaceAfter=10, textColor='#5D6D7E', alignment=TA_CENTER)
    style_body = ParagraphStyle('BodyText', parent=styles['Normal'], fontSize=11, leading=16)

    story = []

    # Markdown parser
    lines = md_content.split('\n')

    for line in lines:
        clean_line = line.strip()
        if not clean_line:
            continue
            
        if clean_line.startswith('# '):
            story.append(Paragraph(clean_line[2:], style_h1))
        
        elif clean_line.startswith('## '):
            story.append(Paragraph(clean_line[3:], style_h2))
            
        elif clean_line.startswith('### '):
            story.append(Paragraph(clean_line[4:], style_h3))

        # Check if it contains ![] img begin, base64 format
        elif clean_line.startswith('![') and '](data:image/png;base64,' in clean_line:
            # Get base64 img data
            try: 
                # Extract the pure base64 data
                base64_data = clean_line.split('base64,')[1].split(')')[0]
                # Transform into binary data
                image_data = base64.b64decode(base64_data)
                # Use it in buffer
                img_buffer = io.BytesIO(image_data)

                # Create ReportLab object
                img = Image(img_buffer, width=300, height=300)
                img.hAlign = 'CENTER'
                story.append(Spacer(1, 10))
                story.append(img)
                story.append(Spacer(1, 20))
            
            except Exception as e:
                print(f"Failed to parse the image: {e}")
                story.append(Paragraph("[Image missing]", style_body))

        else:
            # Process texts
            text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', clean_line)
            story.append(Paragraph(text, style_body))
            story.append(Spacer(1, 6))
    doc.build(story)
    print(f"Coding Agent has finished the analysis. The final report is exported successfully at {target_path}")

def insight_agent_report(state: AgentState):
    imp_statistics_str = state.get("imp_statistics_text", "[]")
    dec_statistics_str = state.get("dec_statistics_text", "[]")

    # Output route
    output_dir_results = state.get("output_results")
    output_pdf_path = os.path.join(output_dir_results, "final_report.pdf")

    # Transform the str into dic or list

    try: 
        imp_data = json.loads(imp_statistics_str)
        dec_data = json.loads(dec_statistics_str)
        # if imp_data is dict wrapped with list, then get the first key
        if isinstance(imp_data, list) and len(imp_data) > 0:
            imp_data = imp_data[0]

    except Exception as e:
        print(f"Failed to parse JSON.")

    charts_markdown = ""

    # 1. Part: imperative conformance result
    hp_cases = imp_data.get("No. of Happy-Path Cases", 0)
    non_hp_cases = imp_data.get("No. of Non-Happy-Path Cases", 0)
    hp_chart_uri = create_pie_chart_base64(
        hp_cases, non_hp_cases,
        "Happy-Path", "Non-Happy-Path", 
        "Result of imperative conformance check against the whole event log"
    )
    charts_markdown += f"## Result of Imperative Conformance Check \n"
    charts_markdown += f"![Happy-Path Pie Chart](data:image/png;base64,{hp_chart_uri})\n\n"

    # 2. Part: declarative conformance result
    charts_markdown += f"## Declarative Conformance Result\n"
    process_atoms_markdown = ""

    for item in dec_data:
        if "PA_id" in item:
            # Process atom heading
            clean_id = item["PA_id"].replace('"', '')
            clean_name = item["name"].replace('"', '')

            md_title = f"{clean_id}: {clean_name}"

            raw_action = item.get("content", {}).get("action", clean_name)
            chart_title = raw_action.replace('"', '')

            # Extract Process Atoms for section 5.
            pa_action_type = item.get("pa_action_type", "N/A")
            source_snippet = item.get("source_snippet", "N/A")
            content = item.get("content", {})
            focus = content.get("constraint_focus", "N/A")
            applicability = content.get("applicability", "N/A")
            action = content.get("action", "N/A")
            purpose = content.get("purpose", "N/A")

            process_atoms_markdown += f"### {clean_id}\n"
            process_atoms_markdown += f"**Name**: {clean_name}\n"
            process_atoms_markdown += f"**Source Snippet**: `{source_snippet}`\n"
            process_atoms_markdown += f"**Content**:\n"
            process_atoms_markdown += f"**&nbsp;&nbsp;&nbsp;&nbsp;Applicability**: {applicability}\n"
            process_atoms_markdown += f"**&nbsp;&nbsp;&nbsp;&nbsp;Action**: {action}\n"
            process_atoms_markdown += f"**&nbsp;&nbsp;&nbsp;&nbsp;Purpose**: {purpose}\n"


        elif "Overall Result" in item:
            md_title = "Result of Declarative Conformance Check"
            chart_title = "Result of pplying all of process atoms at once against the unhappy-path cases"
        else:
            continue

        comp = item.get("No. Compliant Cases", 0)
        non_comp = item.get("No. Non-Compliant Cases", 0)

        chart_uri = create_pie_chart_base64(
            comp, non_comp, 
            "Compliant", "Non-Compliant",
            chart_title)

        # Adding pie charts. '###' is h3 format
        charts_markdown += f"### {md_title}\n"
        charts_markdown += f"![{md_title}](data:image/png;base64,{chart_uri})\n\n"

    # insert charts into the markdown report from insight agent

    final_markdown = ""
    llm_markdown = state.get("report_text", "")


    if "[INSERT_CHARTS_HERE]" in llm_markdown:
        final_markdown = llm_markdown.replace("[INSERT_CHARTS_HERE]", charts_markdown)
    else:
        final_markdown = llm_markdown + "\n\n" + charts_markdown

    if "[INSERT_PROCESS_ATOMS_HERE]" in final_markdown:
        final_markdown = final_markdown.replace("[INSERT_PROCESS_ATOMS_HERE]", process_atoms_markdown)
    else:
        final_markdown += process_atoms_markdown

    export_to_pdf(final_markdown, output_pdf_path)

    print("Insight Agent has exported the report!")

    return {
        # free the memory
        "imp_statistics_text": "",
        "dec_statistics_text": "",
        "report_text": ""
    }

# Self-test
if __name__ == "__main__":
    # Replace your output folder path for final report here:
    output_dir_results = r"C:\Users\USER\Downloads\HyBridgePM\data\output\results"
    os.makedirs(output_dir_results, exist_ok=True)

    # Replace your statistics of imperative check here:
    test_json_imp = """
    [
    {
        "Total of Cases": 4000,
        "No. of Happy-Path Cases": 3000,
        "No. of Non-Happy-Path Cases": 1000,
        "Fitness of Non-Happy-Path Cases": 0.7
    }
    ]
    """
    # Replace your result of declarative check with process atoms here:
    test_json_dec = """
    [
    {
        "PA_id": "Process Atom 1",
        "pa_action_type": "[Ensure]",
        "name": "[Ensure] Remove Payment Block before Clear Invoice",
        "source_snippet": "before the invoice ... Remove Payment Block)",
        "content": {
        "constraint_focus": "[Activity]",
        "applicability": "Invoice clearing process",
        "action": "[Activity] Remove Payment Block must occur before Clear Invoice",
        "purpose": "Ensure invoices are not cleared while still under a payment block."
        },
        "No. Compliant Cases": 319,
        "No. Non-Compliant Cases": 681,
        "Compliance Rate (%)": 31.9
    },
    {
        "PA_id": "Process Atom 2",
        "pa_action_type": "[Ensure]",
        "name": "[Ensure] Match values before Clear Invoice",
        "source_snippet": "invoices can only ... goods receipts for",
        "content": {
        "constraint_focus": "[Attribute]",
        "applicability": "Invoice clearance",
        "action": "[Attribute] Cumulative net worth (EUR) at Clear Invoice must equal the value at Create Purchase Order Item and total recorded invoices' value",
        "purpose": "Verify financial accuracy and matching before executing payment clearance."
        },
        "No. Compliant Cases": 887,
        "No. Non-Compliant Cases": 113,
        "Compliance Rate (%)": 88.7
    },
    {
        "Overall Result": "Check all of process atoms at once",
        "Total of Cases": 1000,
        "No. Compliant Cases": 308,
        "No. Non-Compliant Cases": 692,
        "Compliance Rate (%)": 30.8
    }
    ]
    """
    mock_state = {
        "output_results": output_dir_results,
        "imp_statistics_text": test_json_imp,
        "dec_statistics_text": test_json_dec
    }

    from langgraph.graph import StateGraph, START, END
    
    workflow = StateGraph(AgentState)
    workflow.add_node("Insight Agent", insight_agent)
    workflow.add_node("Insight Agent_Report", insight_agent_report)

    workflow.add_edge(START, "Insight Agent")
    workflow.add_edge("Insight Agent", "Insight Agent_Report")
    workflow.add_edge("Insight Agent_Report", END)

    app = workflow.compile()

    for output in app.stream(mock_state, {"recursion_limit": 3}):
        for node_name, state_update in output.items():
            print(f"\n[The executed node]: {node_name}")
            print(f"\n[State Update]: {state_update}")
       
    print("The test ends.")



