import re
import os
import subprocess
import json
import sys
from pathlib import Path

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage

from hybridge_pm.state import AgentState
from hybridge_pm.llm_config import llm

def coding_agent(state: AgentState):
    print("Step 4: Start Coding Agent (🤖AI Component)...\n")

    # Output route
    output_dir_artifacts = state.get("output_artifacts")
    output_json_path = os.path.join(output_dir_artifacts, "statistics_declarative_check.json")

    # No. Process Atoms

    # Use only the keys in response for template
    prompt_template = ChatPromptTemplate.from_messages([
        ("system", f""" 
        You are an elite Process Mining Python Developer.
        Write a Python script using `pm4py` and `pandas` for query an event log upon according to the given process atoms.\n 
        
        Critical instructions for the script generation:
        1. The script MUST accept the event log file path from the command line using `sys.argv[1]`.\n 
        2. Read the XES file using `pm4py.read_xes(sys.argv[1])` and convert it to a dataframe.\n
        3. The attributes in the given process atoms can be phrased differently. MAP and USE the correct attribute names in `column_names_types`, `unique_activities` and information in the given schema to generate query code for event log.\n{{schema_prompt}}\n
        4. Return ONLY the complete, executable Python code wrapped in ```python ... ```.
        5. When running the script against the event log, it must deliver a conform-ance result in a list of JSON and save it in `{output_json_path}` 
        6. STRICT NO-MOCKING POLICY: You are strictly FORBIDDEN from using placeholders, mock logic or hardcoded probabilities (e.g., `int(total_cases * 0.85)`). You MUST NOT fake the results.
        7. NO TRUNCATION ALLOWED. You will receive exactly {{num_atom_prompt}} process atoms. You MUST write explicit, distinct query code for EVERY SINGLE ONE of them, from Atom 1 to Atom {{num_atom_prompt}}. 
        8. REQUIRED CODE STRUCTURE (STRICT COPY-PASTE):
           You are acting as a strict code-completion engine. You MUST copy the exact skeleton below character-by-character. 
           NEVER summarize, rephrase, or shorten the `# ACTION RULE` and the `# ACTION APPLICABILITY` comments.
           <<< TEMPLATE START >>>
           {{checklist_template}}
           <<< TEMPLATE END >>>
        """),
        ("human", "Implement the logic for these process atoms in Python script: {atom_prompt}")
    ])

    coding_chain = prompt_template | llm

    schema_text = state.get("schema_text", "")
    atom_text = state.get("process_atom_text", "")
    atom_num = state.get("num_process_atom", 0)

    # extract query action into the prompt template
    original_atoms = json.loads(atom_text)

    checklist_template = ""
    atom_variable_names = []

    for i, atom in enumerate(original_atoms, 1):
        content = atom.get("content", {})
        applicability_text = content.get("applicability", "")
        action_text = content.get("action", "")
        atom_id = atom.get("PA_id", f"Process Atom {i}")

        var_name = f"pa{i}_compliant"
        atom_variable_names.append((atom_id, var_name)) 
        
        checklist_template += f'# DO NOT MODIFY THE FOLLOWING 3 LINES\n'
        checklist_template += f'print("Evaluating {atom_id}...", flush=True)\n'
        checklist_template += f'# ACTION APPLICABILITY: {applicability_text}\n'
        checklist_template += f'# ACTION RULE: {action_text}\n'

        checklist_template += f'# Write your query logic here to find compliant cases:\n'
        checklist_template += f'# (You MUST define a set of compliant case IDs named exactly `{var_name}`)\n\n\n'
        
    checklist_template += f'# OVERALL RESULT EVALUATION & JSON EXPORT \n'
    checklist_template += f'# (DO NOT MODIFY THIS BLOCK. IT HANDLES THE AGGREGATION AUTOMATICALLY)\n'

    checklist_template += f'results = []\n'
    checklist_template += f'atoms = [\n'
    # Create the array of the pa compliant set
    for atom_id, var_name in atom_variable_names:
        checklist_template += f'    ("{atom_id}", set({var_name})),\n'
    checklist_template += f']\n\n'

    # set.intersection for overall result
    checklist_template += f'if atoms:\n'
    checklist_template += f'    compliant_cases_overall = set.intersection(*(comp_set for _, comp_set in atoms))\n'
    checklist_template += f'else:\n'
    checklist_template += f'    compliant_cases_overall = set()\n\n'

    # append the result
    checklist_template += f'for name, compliant_set in atoms:\n'
    checklist_template += f'    c_count = len(compliant_set)\n'
    checklist_template += f'    nc_count = total_cases - c_count\n'
    checklist_template += f'    results.append({{\n'
    checklist_template += f'        "PA_id": name,\n'
    checklist_template += f'        "No. Compliant Cases": c_count,\n'
    checklist_template += f'        "No. Non-Compliant Cases": nc_count,\n'
    checklist_template += f'        "Compliance Rate (%)": round((c_count / total_cases) * 100, 2) if total_cases > 0 else 0.0\n'
    checklist_template += f'    }})\n\n'

    # Overall Result
    checklist_template += f'overall_c = len(compliant_cases_overall)\n'
    checklist_template += f'results.append({{\n'
    checklist_template += f'    "Overall Result": "Check all of process atoms at once",\n'
    checklist_template += f'    "Total No. Cases": total_cases,\n'
    checklist_template += f'    "No. Compliant Cases": overall_c,\n'
    checklist_template += f'    "No. Non-Compliant Cases": total_cases - overall_c,\n'
    checklist_template += f'    "Compliance Rate (%)": round((overall_c / total_cases) * 100, 2) if total_cases > 0 else 0.0\n'
    checklist_template += f'}})\n'

    response = coding_chain.invoke({
        "schema_prompt": schema_text,
        "atom_prompt": atom_text,
        "num_atom_prompt": atom_num,
        "checklist_template": checklist_template
    })

    # transform reponse into text
    text_content = response.content

    if isinstance(text_content, list):
        text_content = "".join([item.get("text", "") if isinstance(item, dict) else str(item) for item in text_content])
    elif not isinstance(text_content, str):
        text_content = str(text_content)

    # separate code from the text
    code_block = re.search(r"```python(.*?)```", text_content, re.DOTALL)
    pure_code = code_block.group(1).strip() if code_block else text_content.strip()

    # save the code with Path module for the writing function
    output_dir_results = state.get("output_results")
    output_py_path = Path(output_dir_results) / "declarative_query_code.py"
    output_py_path.write_text(pure_code, encoding="utf-8")

    print(f"The code is generated and successfully saved at {output_py_path}\n")

    return state

def coding_agent_test(state: AgentState):
    print("Step 5: Start testing the generated code from Coding Agent against the small event log...\n")

    # code path
    code_dir = state.get("output_results")
    code_path = os.path.join(code_dir, "declarative_query_code.py")

    test_event_log_path = state.get("test_event_log")
    current_round = state.get("attempts", 0) + 1

    try:
        subprocess.run(
            ["python", code_path, test_event_log_path],
            capture_output=True, text=True, check=True
        )
        print("The test is finished successfully without error!\n")
        return {"is_successful": True, "attempts": current_round}

    except subprocess.CalledProcessError as e:
        print("There are bugs! Coding agent will read them.\n")
        error_message = f"The following errors are found in the code:{e.stderr} \nPlease fix the code."
        return {"coding_message": [HumanMessage(content=error_message)], "is_successful": False, "attempts": current_round}

def check_test_success(state: AgentState) -> str:
    if state["is_successful"]:
        return "success"
    elif state.get("attempts", 0) >= 3:
        print("Maximal attempts reach. Program ends")
        return "end"
    else:
        return "fail"

def coding_agent_query(state:AgentState):
    print("Step 6: Start Declarative Conformance Check against the event log of unhappy-path cases with the code from Coding Agent...\n")

    unhappy_path_event_log = state.get("unhappy_path_event_log")
    # code path
    code_dir = state.get("output_results")
    code_path = os.path.join(code_dir, "declarative_query_code.py")

    try:
        subprocess.run(
            ["python", code_path, unhappy_path_event_log],
            capture_output=True, text=True, check=True
        )
        process = subprocess.Popen(
            ["python", code_path, unhappy_path_event_log],
            stdout=subprocess.PIPE, 
            stderr=subprocess.STDOUT, # print also when error occurs
            text=True,
            bufsize=1 # Enable line buffering; output is flushed on every newline
            )

        full_output = []

        for line in process.stdout:
            # 1. Print the state in the terminal
            sys.stdout.write(line)
            sys.stdout.flush()
            full_output.append(line)
            
        # wait for the subprocess and returncode
        process.wait()
        
        # The subprocess crashes when returncode is not 0,
        if process.returncode != 0:
            error_msg = "".join(full_output)
            sys.exit(f"Subprocess Failed!\nError message:\n{error_msg}")

    except Exception as e:
        sys.exit(f"Failed running the generated code: {e}")

    output_dir_artifacts = state.get("output_artifacts")
    output_json_path = os.path.join(output_dir_artifacts, "statistics_declarative_check.json")

    with open(output_json_path, "r", encoding="utf-8") as f:
        statistics_text = f.read()

    # Aligning and standardize the JSON format for the next step:
    try:
        parsed_data = json.loads(statistics_text)

    except json.JSONDecodeError:
        sys.exit("The file is not JSON format! The pipeline ends")

    normalized_list = parsed_data if isinstance(parsed_data, list) else []
    
    # if it is wrapped with dict
    if isinstance(parsed_data, dict):
        # find out the list of process atoms
        for key, value in parsed_data.items():
            if isinstance(value, list):
                normalized_list.extend(value)
                
            # correct it when overall result is in the false place
            elif isinstance(value, dict) and ("Overall Result" in value or "Total of Cases" in value):
                normalized_list.append(value)

    # Add the details of process atoms if they are fogotten           
    original_atoms_text = state.get("process_atom_text", "[]")

    try:
        original_atoms = json.loads(original_atoms_text)

        # Build id dict
        original_num_dict = {}

        # Get the index of process atom as the key 
        for atom in original_atoms:
            if isinstance(atom, dict) and "PA_id" in atom:
                match = re.search(r'\d+', str(atom["PA_id"]))
                if match:
                    num_id = int(match.group())
                    original_num_dict[num_id] = atom

        for i, item in enumerate(normalized_list):
            if not isinstance(item, dict):
                continue

            # Skip Overall Result
            if "Overall Result" in item or "Total of Cases" in item:
                continue

            found_num_id = None

            # possible generated keys by AI
            possible_keys = ["PA_id", "Process Atom", "Atom_id", "id", "Atom", "PA"]

            for key in possible_keys:
                if key in item:
                # Find the numg34
                    match = re.search(r'\d+', str(item[key]))
                    if match:
                        found_num_id = int(match.group())
                        # Clean the false key name
                        if key != "PA_id":
                            del item[key]
                        break
            if found_num_id is not None and found_num_id in original_num_dict:
                original_atom = original_num_dict[found_num_id]
                # ** build original data + calculated results, then correct the key name PA_id
                normalized_list[i] = {**original_atom, **item, "PA_id": original_atom["PA_id"]}
                    
    except json.JSONDecodeError:
            sys.exit("Failed to read the extracted process atoms! The pipeline ends")

    with open(output_json_path, "w", encoding="utf-8") as f:
            json.dump(normalized_list, f, indent=4, ensure_ascii=False)

    statistics_text = json.dumps(normalized_list, indent=4, ensure_ascii=False)

    print("The declarative check with rules of Process Atom is finished! The statistics will be analyzed by Insight Agent.\n")

    return {
        "dec_statistics_text": statistics_text,
        # free memory
        "process_atom_text": "",
        "schema_text": "",
        "test_event_log": "",
        "unhappy_path_event_log": ""
    }
    
# Self-test
if __name__ == "__main__":
    # Replace your input file for test evet log & unhappy path event log here:
    test_event_log_path = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts\test_event_log.xes"
    unhappy_log_path = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts\non_happy_path_event_log.xes"
    # Replace your output folder for statistics of declarative check here:
    output_dir_artifacts = r"C:\Users\USER\Downloads\HyBridgePM\data\output\artifacts"
    # Replace your output folder for query code here:
    output_dir_results = r"C:\Users\USER\Downloads\HyBridgePM\data\output\results"
    os.makedirs(output_dir_artifacts, exist_ok=True)
    os.makedirs(output_dir_results, exist_ok=True)

    # Replace text of your schema here:
    schema_text = """
{
    "column_names_types": {
        "User": "str",
        "org:resource": "str",
        "concept:name": "str",
        "Cumulative net worth (EUR)": "float64",
        "time:timestamp": "datetime64[us, UTC]",
        "case:Spend area text": "str",
        "case:Company": "str",
        "case:Document Type": "str",
        "case:Sub spend area text": "str",
        "case:Purchasing Document": "str",
        "case:Purch. Doc. Category name": "str",
        "case:Vendor": "str",
        "case:Item Type": "str",
        "case:Item Category": "str",
        "case:Spend classification text": "str",
        "case:Source": "str",
        "case:Name": "str",
        "case:GR-Based Inv. Verif.": "bool",
        "case:Item": "str",
        "case:concept:name": "str",
        "case:Goods Receipt": "bool"
    },
    "time_format": "ISO (2018-01-01 02:42:00+00:00)",
    "case_id_column": "case:concept:name",
    "activity_column": "concept:name",
    "timestamp_column": "time:timestamp",
    "total_cases": 117454,
    "total_events": 689777,
    "unique_activities": [
        "Create Purchase Order Item",
        "Receive Order Confirmation",
        "Record Goods Receipt",
        "Record Invoice Receipt",
        "Vendor creates invoice",
        "Clear Invoice",
        "Change Quantity",
        "Change Delivery Indicator",
        "Vendor creates debit memo",
        "Cancel Subsequent Invoice",
        "Remove Payment Block",
        "Change Price",
        "Cancel Invoice Receipt",
        "Delete Purchase Order Item",
        "Reactivate Purchase Order Item",
        "Update Order Confirmation",
        "Block Purchase Order Item",
        "Change Approval for Purchase Order",
        "Release Purchase Order",
        "Cancel Goods Receipt",
        "Record Subsequent Invoice",
        "Create Purchase Requisition Item",
        "Set Payment Block",
        "Change Storage Location",
        "Change Currency",
        "Change payment term",
        "Change Final Invoice Indicator",
        "Release Purchase Requisition"
    ],
    "unique_resources": [
        "batch_03",
        "user_029",
        "user_030",
        "user_024",
        "NONE",
        "user_002",
        "user_007",
        "user_004",
        "user_033",
        "user_034",
        "user_018",
        "user_036",
        "user_001",
        "user_035",
        "user_006",
        "user_037",
        "user_012",
        "user_005",
        "batch_02",
        "user_008",
        "user_039",
        "user_040",
        "batch_00",
        "batch_01",
        "user_041",
        "user_042",
        "user_038",
        "user_045",
        "user_048",
        "user_046",
        "user_013",
        "user_047",
        "user_050",
        "user_049",
        "user_054",
        "user_055",
        "user_056",
        "user_051",
        "batch_05",
        "user_011",
        "user_060",
        "user_062",
        "user_059",
        "user_063",
        "user_032",
        "user_031",
        "user_064",
        "user_066",
        "user_067",
        "user_068",
        "user_058",
        "user_069",
        "user_065",
        "user_070",
        "user_071",
        "user_073",
        "user_015",
        "user_052",
        "user_074",
        "user_075",
        "user_076",
        "user_078",
        "user_079",
        "user_081",
        "user_080",
        "user_077",
        "user_082",
        "user_019",
        "user_083",
        "user_053",
        "user_085",
        "user_086",
        "user_087",
        "user_088",
        "user_089",
        "user_090",
        "user_092",
        "user_093",
        "user_094",
        "user_095",
        "user_096",
        "user_097",
        "user_098",
        "user_100",
        "user_101",
        "user_102",
        "user_107",
        "user_108",
        "user_109",
        "user_114",
        "user_115",
        "user_104",
        "batch_04",
        "user_120",
        "user_121",
        "user_122",
        "user_123",
        "user_124",
        "user_119",
        "user_125",
        "user_127",
        "user_130",
        "user_133",
        "user_134",
        "user_105",
        "user_057",
        "user_135",
        "user_137",
        "user_139",
        "user_140",
        "user_141",
        "user_044",
        "batch_08",
        "user_142",
        "user_126",
        "user_106",
        "user_146",
        "user_147",
        "user_150",
        "user_151",
        "batch_09",
        "user_152",
        "user_099",
        "user_154",
        "user_043",
        "user_156",
        "user_157",
        "user_158",
        "batch_11",
        "user_159",
        "user_163",
        "user_061",
        "user_164",
        "batch_12",
        "user_167",
        "user_168",
        "user_169",
        "user_170",
        "user_172",
        "user_091",
        "user_174",
        "user_118",
        "user_175",
        "user_162",
        "user_176",
        "user_177",
        "user_084",
        "user_171",
        "user_179",
        "user_181",
        "user_020",
        "user_148",
        "user_023",
        "user_182",
        "user_184",
        "user_185",
        "user_187",
        "user_188",
        "user_189",
        "user_191",
        "user_192",
        "user_193",
        "user_195",
        "user_196",
        "user_197",
        "batch_06",
        "user_198",
        "user_199",
        "user_190",
        "user_204",
        "user_207",
        "user_213",
        "user_103",
        "user_215",
        "user_216",
        "user_153",
        "user_112",
        "user_205",
        "user_218",
        "user_027",
        "user_220",
        "user_201",
        "user_221",
        "user_224",
        "user_227",
        "user_229",
        "user_230",
        "user_231",
        "user_233",
        "user_232",
        "user_234",
        "user_155",
        "user_210",
        "user_237",
        "user_238",
        "user_113",
        "user_239",
        "user_240",
        "user_117",
        "user_241",
        "user_212",
        "user_242",
        "user_243",
        "user_235",
        "user_244",
        "user_208",
        "batch_07",
        "user_131",
        "user_186",
        "user_245",
        "user_246",
        "user_111",
        "user_247",
        "user_248",
        "user_250",
        "user_252",
        "user_253",
        "user_254",
        "user_257",
        "user_180",
        "batch_13",
        "user_203",
        "user_259",
        "user_225",
        "user_261",
        "user_262",
        "user_178",
        "user_265",
        "user_260",
        "user_194",
        "user_269",
        "user_270",
        "user_209",
        "user_256",
        "user_272",
        "user_274",
        "user_275",
        "user_276",
        "user_211",
        "user_072",
        "user_136",
        "user_280",
        "user_281",
        "user_282",
        "user_277",
        "batch_14",
        "user_138",
        "user_258",
        "user_294",
        "user_295",
        "user_296",
        "user_183",
        "user_297",
        "user_161",
        "user_298",
        "user_271",
        "user_299",
        "user_300",
        "user_301",
        "user_255",
        "user_302",
        "user_306",
        "user_308",
        "user_310",
        "user_312",
        "user_314",
        "user_315",
        "user_316",
        "user_317",
        "user_318",
        "user_319",
        "user_313",
        "user_226",
        "user_263",
        "user_321",
        "user_284",
        "user_322",
        "user_307",
        "user_202",
        "user_326",
        "user_293",
        "user_328",
        "user_330",
        "user_331",
        "user_332",
        "user_206",
        "user_334",
        "user_335",
        "user_342",
        "user_343",
        "user_344",
        "user_345",
        "user_346",
        "user_347",
        "user_349",
        "user_350",
        "user_351",
        "user_214",
        "user_353",
        "user_333",
        "user_236",
        "user_311",
        "user_355",
        "user_356",
        "user_358",
        "user_359",
        "user_283",
        "user_360",
        "user_129",
        "user_361",
        "user_364",
        "user_357",
        "user_366",
        "user_367",
        "user_352",
        "user_348",
        "user_329",
        "user_305",
        "user_217",
        "user_369",
        "user_370",
        "user_327",
        "user_371",
        "user_363",
        "user_368",
        "user_173",
        "user_251",
        "user_143",
        "user_324",
        "user_323",
        "user_374",
        "user_286",
        "user_377",
        "user_376",
        "user_378",
        "user_379",
        "user_381",
        "user_372",
        "user_383",
        "user_384",
        "user_264",
        "user_386",
        "user_388",
        "user_228",
        "user_389",
        "user_390",
        "user_391",
        "user_394",
        "user_395",
        "user_375",
        "user_398",
        "user_268",
        "user_399",
        "user_400",
        "user_401",
        "user_403",
        "user_149",
        "user_404",
        "user_393",
        "user_406",
        "user_408",
        "user_409",
        "user_410",
        "user_407",
        "user_387",
        "user_337",
        "user_412",
        "user_413",
        "user_414",
        "user_415",
        "user_416",
        "user_417",
        "user_419",
        "user_421",
        "user_422",
        "user_396",
        "user_304",
        "user_423",
        "user_424",
        "user_425",
        "user_336",
        "user_427",
        "user_428",
        "user_432",
        "user_429",
        "user_325",
        "batch_16",
        "user_411",
        "user_433",
        "batch_17",
        "user_430",
        "user_435",
        "user_436",
        "user_438",
        "user_439",
        "user_440",
        "user_441",
        "user_442",
        "user_446",
        "user_447",
        "user_448",
        "user_449",
        "user_450",
        "user_451",
        "user_452",
        "user_453",
        "user_454",
        "user_455",
        "user_456",
        "user_457",
        "user_458",
        "user_459",
        "user_460",
        "user_462",
        "user_463",
        "user_464",
        "user_465",
        "user_466",
        "user_467",
        "user_468",
        "user_469",
        "user_470",
        "user_461",
        "user_471",
        "user_472",
        "user_473",
        "user_474",
        "user_475",
        "user_476",
        "user_477",
        "user_478",
        "user_479",
        "user_481",
        "user_482",
        "user_483",
        "user_484",
        "user_487",
        "user_488",
        "user_490",
        "user_491",
        "user_492",
        "user_493",
        "user_494",
        "user_495",
        "user_496",
        "user_497",
        "user_485",
        "user_498",
        "user_499",
        "user_501",
        "user_502",
        "user_437",
        "user_503",
        "user_504",
        "user_506",
        "user_507",
        "user_508",
        "user_509",
        "user_480",
        "user_510",
        "user_511",
        "user_513",
        "user_486",
        "user_514",
        "user_515",
        "user_516",
        "user_517",
        "user_518",
        "user_519",
        "user_521",
        "user_522",
        "user_523",
        "user_525",
        "user_526",
        "user_527",
        "user_528",
        "user_529",
        "user_530",
        "user_531",
        "user_533",
        "user_535",
        "user_536",
        "user_537",
        "user_539",
        "user_540",
        "user_222",
        "user_541",
        "user_542",
        "user_543",
        "user_544",
        "user_545",
        "user_547",
        "user_548",
        "user_550",
        "user_551",
        "user_552",
        "user_553",
        "user_555",
        "user_557",
        "user_558",
        "user_559",
        "user_560",
        "user_561",
        "user_562",
        "user_563",
        "user_564",
        "user_565",
        "user_567",
        "user_568",
        "user_569",
        "user_570",
        "user_571",
        "user_572",
        "user_573",
        "user_574",
        "user_575",
        "user_577",
        "user_578",
        "user_580",
        "user_581",
        "user_582",
        "user_583",
        "user_584",
        "user_585",
        "user_586",
        "user_587",
        "user_588",
        "user_591",
        "user_592",
        "user_593",
        "user_594",
        "user_595",
        "user_596",
        "batch_19",
        "user_116",
        "user_597",
        "user_017",
        "user_599",
        "user_600",
        "user_576"
    ]
}
    """
    # Replace text of your process atoms here:
    process_atom_text = """
    [
        {
            "PA_id": "Process Atom 1",
            "pa_action_type": "[Ensure]",
            "name": "[Ensure] Record Goods Receipt occurs for items requiring verification",
            "source_snippet": "verification, the process ... physical fulfillment has occurred.",
            "content": {
                "constraint_focus": "[Activity]",
                "applicability": "purchase items belonging to categories that require physical goods receipt verification",
                "action": "[Activity] exists(Goods Receipt)",
                "purpose": "To certify that physical fulfillment has occurred before proceeding."
            }
        },
        {
            "PA_id": "Process Atom 2",
            "pa_action_type": "[Ensure]",
            "name": "[Ensure] Record Invoice Receipt occurs for standard procurement items",
            "source_snippet": "workflow, the process ... the sub-ledger.",
            "content": {
                "constraint_focus": "[Activity]",
                "applicability": "standard procurement items entering the financial accounting workflow",
                "action": "[Activity] exists(Invoice Registration)",
                "purpose": "To establish a recognized financial liability on the sub-ledger."
            }
        },
        {
            "PA_id": "Process Atom 3",
            "pa_action_type": "[Ensure]",
            "name": "[Ensure] Early registered invoices are not cleared until all goods are received",
            "source_snippet": "early invoicing with ... has been received",
            "content": {
                "constraint_focus": "[Multi-Attribute]",
                "applicability": "purchase order permits early invoicing with GR-based invoice verification flag disabled and invoice is registered earlier than goods receipt",
                "action": "[Multi-Attribute] timestamp(Clear Invoice) > timestamp(Goods Receipt for full PO amount)",
                "purpose": "To prevent invoice clearing before all physical goods for the entire purchase order have been received."
            }
        },
        {
            "PA_id": "Process Atom 4",
            "pa_action_type": "[Ensure]",
            "name": "[Ensure] Payment block removal occurs after or simultaneously with goods receipt",
            "source_snippet": "payment block removal ... in transit.",
            "content": {
                "constraint_focus": "[Time]",
                "applicability": "process instance with an early-registered and blocked invoice",
                "action": "[Time] timestamp(Remove Payment Block) >= timestamp(Goods Receipt)",
                "purpose": "Ensuring that no blocked invoice is released while physical goods are still in transit."
            }
        },
        {
            "PA_id": "Process Atom 5",
            "pa_action_type": "[Ensure]",
            "name": "[Ensure] Payment block removal must be executed by automated batch job or user",
            "source_snippet": "occurs within a ... a user.",
            "content": {
                "constraint_focus": "[Resource]",
                "applicability": "when a payment block removal activity occurs within a process instance",
                "action": "[Resource] resource(Remove Payment Block) IN ('automated background batch job', 'user')",
                "purpose": "To enforce strict segregation of duties and system access governance."
            }
        },
        {
            "PA_id": "Process Atom 6",
            "pa_action_type": "[Ensure]",
            "name": "[Ensure] Three-way matching monetary reconciliation equality",
            "source_snippet": "three records. Any ... blocks settlement.",
            "content": {
                "constraint_focus": "[Attribute]",
                "applicability": "when executing final invoice payment clearing",
                "action": "[Attribute] sum(Goods Receipt Amount) == sum(Invoice Amount) == Purchase Order Net Worth",
                "purpose": "To enforce rigorous three-way matching across PO, Goods Receipt, and Invoice Receipt records."
            }
        },
        {
            "PA_id": "Process Atom 7",
            "pa_action_type": "[Ensure]",
            "name": "[Ensure] Final invoice clearing executes for completed procurement items",
            "source_snippet": "and invoice registration, ... vendor liability.",
            "content": {
                "constraint_focus": "[Activity]",
                "applicability": "procurement items that have successfully completed both goods receipt and invoice registration",
                "action": "[Activity] exists(Final Invoice Clearing)",
                "purpose": "To ensure complete financial lifecycle closure and accurate general ledger reconciliation."
            }
        }
    ]
    """

        # Replace no. of process atom here:
    num_process_atom = 9

    mock_state = {
        "test_event_log": test_event_log_path,
        "unhappy_path_event_log": unhappy_log_path,
        "process_atom_text": process_atom_text,
        "num_process_atom": num_process_atom,
        "schema_text": schema_text,
        "output_artifacts": output_dir_artifacts,
        "output_results": output_dir_results
    }

    from langgraph.graph import StateGraph, START, END

    workflow = StateGraph(AgentState)
    workflow.add_node("Coding Agent", coding_agent)
    workflow.add_node("Coding Agent_Test", coding_agent_test)
    workflow.add_node("Coding Agent_Query", coding_agent_query)

    workflow.add_edge(START, "Coding Agent")
    workflow.add_edge("Coding Agent", "Coding Agent_Test")
    workflow.add_conditional_edges("Coding Agent_Test", check_test_success, {
        "success": "Coding Agent_Query",
        "end": END,
        "fail": "Coding Agent"
    })
    workflow.add_edge("Coding Agent_Query", END)

    app = workflow.compile()

    print("Start Self-test of Coding Cgent now...")

    # recursion limit counts when it enters into a node.
    for output in app.stream(mock_state, {"recursion_limit": 6}):
        for node_name, state_update in output.items():
            print(f"\n[The executed node]: {node_name}")
            print(f"\n[State Update]: {state_update}")
    print("The test ends.")


