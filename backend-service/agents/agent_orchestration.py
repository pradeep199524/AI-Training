import os
from typing import TypedDict, Optional, List, Dict, Any
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, START, END

from agents.agent_tools import agent_sql_tool, agent_retrieval_tool

# ==========================================================================
# 1. LLM SETUP & STRUCTURED OUTPUT SCHEMA
# ==========================================================================
agent_llm = ChatOpenAI(
    base_url=os.getenv("AGENT_LLM_BASE_URL", "http://localhost:1234/v1"),
    api_key=os.getenv("AGENT_LLM_API_KEY", "lm-studio"),
    model=os.getenv("AGENT_LLM_MODEL", "meta-llama-3.1-8b-instruct"),
    temperature=0.1
)

class ExecutiveReport(BaseModel):
    title: str = Field(description="Title of the executive report.")
    executive_summary: str = Field(description="A concise 2-sentence summary of findings.")
    key_metrics: List[str] = Field(description="Key data points, metrics, or records retrieved from SQL database.")
    policy_compliance: str = Field(description="Context or compliance findings from ChromaDB English policy documents.")
    recommended_action: str = Field(description="Actionable recommendations based on the SQL data and policy rules.")

# ==========================================================================
# 2. GRAPH STATE DEFINITION
# ==========================================================================
class ReportAgentState(TypedDict):
    user_query: str
    sql_data: Optional[str]
    retrieved_docs: Optional[str]
    final_report: Optional[ExecutiveReport]

# ==========================================================================
# 3. WORKER AGENT NODES
# ==========================================================================

def sql_agent_node(state: ReportAgentState) -> Dict[str, Any]:
    """SQL Agent: Generates PostgreSQL queries for JSONB cleaned_csv_records."""
    print("--- [AGENT: SQL] Generating SQL query for JSONB table ---")
    user_query = state["user_query"]
    
    prompt = f"""You are a PostgreSQL expert. Write a query to fetch employee data for this user request:
"{user_query}"

Database Table Schema:
- Table name: public.cleaned_csv_records
- JSONB Column name: row_data
- JSONB Keys inside row_data:
  * 'EmployeeID' (e.g. "1001")
  * 'Name' (e.g. "Employee_1")
  * 'Department' (e.g. "Sales", "HR", "Finance", "Engineering", "Support")
  * 'City' (e.g. "Delhi", "Mumbai", "Hyderabad", "Pune", "Bengaluru")
  * 'Performance' (e.g. "Good", "Average", "Excellent")
  * 'Salary' (e.g. "77000")
  * 'ExperienceYears' (e.g. "2")

SQL Writing Rules:
1. Extract JSONB fields using row_data->>'KeyName', for example:
   SELECT 
       row_data->>'EmployeeID' AS employee_id,
       row_data->>'Name' AS name,
       row_data->>'Department' AS department,
       row_data->>'City' AS city,
       row_data->>'Performance' AS performance,
       row_data->>'Salary' AS salary
   FROM public.cleaned_csv_records
2. For text comparisons (City, Department, Performance), use ILIKE or LOWER() for fuzzy matching.
   Example: LOWER(row_data->>'City') ILIKE '%bengaluru%' OR LOWER(row_data->>'City') ILIKE '%bangalore%'
3. Return ONLY the raw SQL query. No explanations, no markdown syntax, no ```sql wrappers.
"""
    
    response = agent_llm.invoke([SystemMessage(content=prompt)])
    raw_sql = response.content.strip().replace("```sql", "").replace("```", "").strip()
    
    print(f"[AGENT: SQL] Generated Query: {raw_sql}")
    db_result = agent_sql_tool.invoke(raw_sql)
    
    return {"sql_data": db_result}


def retrieval_agent_node(state: ReportAgentState) -> Dict[str, Any]:
    """Retrieval Agent: Formulates semantic search terms for ChromaDB vector store."""
    print("--- [AGENT: RETRIEVAL] Extracting search keywords for ChromaDB ---")
    user_query = state["user_query"]
    
    prompt = f"""Extract 2-3 core search keywords from this prompt to query an English document vector database:
"{user_query}"
Return ONLY the search keywords as plain text.
"""
    
    keywords = agent_llm.invoke([SystemMessage(content=prompt)]).content.strip()
    print(f"[AGENT: RETRIEVAL] Extracted Keywords: {keywords}")
    
    docs_result = agent_retrieval_tool.invoke(keywords)
    return {"retrieved_docs": docs_result}


def report_generator_node(state: ReportAgentState) -> Dict[str, Any]:
    """Report Generator Agent: Synthesizes SQL and ChromaDB results into a Pydantic ExecutiveReport."""
    print("--- [AGENT: REPORT GENERATOR] Synthesizing executive report ---")
    
    query = state["user_query"]
    sql_info = state.get("sql_data", "No SQL database records available.")
    docs_info = state.get("retrieved_docs", "No policy documents retrieved.")
    
    prompt = f"""You are an Executive Enterprise Data Assistant. 
Analyze the provided database records and policy context to produce a structured executive report addressing the user's request.

User Request: {query}

Database Information (SQL):
{sql_info}

Policy Document Context (ChromaDB):
{docs_info}
"""

    structured_llm = agent_llm.with_structured_output(ExecutiveReport)
    report = structured_llm.invoke([SystemMessage(content=prompt)])
    
    return {"final_report": report}

# ==========================================================================
# 4. BUILD LANGGRAPH WORKFLOW
# ==========================================================================
builder = StateGraph(ReportAgentState)

builder.add_node("sql_agent", sql_agent_node)
builder.add_node("retrieval_agent", retrieval_agent_node)
builder.add_node("report_agent", report_generator_node)

# Execution Flow: START -> SQL -> Retrieval -> Report -> END
builder.add_edge(START, "sql_agent")
builder.add_edge("sql_agent", "retrieval_agent")
builder.add_edge("retrieval_agent", "report_agent")
builder.add_edge("report_agent", END)

report_workflow = builder.compile()