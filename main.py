import os
import json
from typing import TypedDict, Dict, Any
from pydantic import BaseModel, ValidationError
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq

groq_api_key = os.getenv("GROQ_API_KEY")

model = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.5,
    groq_api_key=groq_api_key
)

def clean_json_output(text: str) -> str:
    # llms sometimes wrap json in markdown block quotes, so we strip those out
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()

def call_llm(prompt: str):
    # pass the prompt to groq and grab the text response
    response = model.invoke([("user", prompt)])
    return clean_json_output(response.content)

# this defines the data structure that gets passed through our nodes
class AppState(TypedDict):
    user_input: str
    intent: Dict[str, Any]
    design: Dict[str, Any]
    schema: Dict[str, Any]
    validated: bool
    errors: str

def extract_intent(state: AppState):
    # first step: figure out what the user actually wants to build
    prompt = f"""
    Convert this into structured intent JSON:
    {state["user_input"]}

    Output strictly JSON format:
    {{
      "features": [],
      "roles": [],
      "pages": []
    }}
    """
    
    result = call_llm(prompt)
    
    try:
        state["intent"] = json.loads(result)
    except:
        state["intent"] = {}
        state["errors"] = "Failed to parse intent."
        
    return state

def design_system(state: AppState):
    # map out the architecture based on the parsed intent
    prompt = f"""
    Convert this intent into system design:
    {state["intent"]}

    Include:
    - entities
    - relationships
    - roles
    
    Output strictly JSON format.
    """
    
    result = call_llm(prompt)
    
    try:
        state["design"] = json.loads(result)
    except:
        state["design"] = {}
        state["errors"] = "Failed to design the system."
        
    return state

def generate_schema(state: AppState):
    # create the detailed configuration for ui, api, db, and auth
    prompt = f"""
    Generate full app schema from this design:
    {state["design"]}

    Return JSON with:
    - ui
    - api
    - database
    - auth
    """
    
    result = call_llm(prompt)
    
    try:
        state["schema"] = json.loads(result)
    except:
        state["schema"] = {}
        state["errors"] = "Failed to generate schema."
        
    return state

# we use this pydantic model to enforce the structure of our generated output
class AppSchema(BaseModel):
    ui: dict
    api: dict
    database: dict
    auth: dict

def validate_schema(state: AppState):
    # check if the generated schema matches our required structure
    try:
        AppSchema(**state["schema"])
        state["validated"] = True
        return state
    except ValidationError as e:
        state["validated"] = False
        state["errors"] = str(e)
        return state

def repair_schema(state: AppState):
    # if validation fails, we ask the model to fix its own mistakes based on the error
    prompt = f"""
    Fix this JSON schema:
    {state["schema"]}

    Errors found:
    {state["errors"]}

    Return corrected JSON only.
    """
    
    result = call_llm(prompt)
    
    try:
        state["schema"] = json.loads(result)
    except:
        pass
        
    return state

def should_repair(state: AppState):
    # decide the next step based on validation results
    if state["validated"]:
        return "end"
    return "repair"

# set up the execution flow using langgraph
builder = StateGraph(AppState)

builder.add_node("intent", extract_intent)
builder.add_node("design", design_system)
builder.add_node("schema", generate_schema)
builder.add_node("validate", validate_schema)
builder.add_node("repair", repair_schema)

# define how data moves between our functions
builder.set_entry_point("intent")
builder.add_edge("intent", "design")
builder.add_edge("design", "schema")
builder.add_edge("schema", "validate")

# route to repair if validation fails, otherwise wrap up
builder.add_conditional_edges(
    "validate",
    should_repair,
    {
        "repair": "repair",
        "end": END
    }
)

builder.add_edge("repair", "validate")

graph = builder.compile()

if __name__ == "__main__":
    # test the pipeline with a sample prompt
    user_prompt = "Build a CRM with login, contacts, dashboard, role-based access, and premium plan"
    
    result = graph.invoke({
        "user_input": user_prompt,
        "intent": {},
        "design": {},
        "schema": {},
        "validated": False,
        "errors": ""
    })
    
    print("\nFinal Output:\n")
    print(json.dumps(result.get("schema", {}), indent=2))