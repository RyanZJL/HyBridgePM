# HyBridgePM (Hybrid Bridging for Process Mining)

Welcome to **HyBridgePM**! 

## Topic
Establishing Bridge between
1. **Imperativen Workflows** (
2. **Deklarativen Constraints** (

## 🛠️ Tech Stack
* Python 3.12+
* langgraph==1.2.11
* langchain-community==0.4.2
* pandas==3.0.5
* pm4py==2.7.23.8
* pypdf==6.18.0
* pydantic==2.13.5
* python-dotenv==1.2.3
* typing-inspection==0.4.4
* typing_extensions==4.16.0
* pandas==3.0.5
* matplotlib==3.11.1
* reportlab==5.1.0

## 🚀 Installation & Execution
1. Virtuelles Environment aktivieren
2. `pip install -r requirements.txt` ausführen
3. Confirm the paths of input and output in pipeline.py. Ensure the three necessary inputs, bpmn_diagram.bpmn, event_log.xes/csv, sop.txt/pdf, are in the input folder.
4. Give the command in terminal `python -m hybridge_pm.pipeline`