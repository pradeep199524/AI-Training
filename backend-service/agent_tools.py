# backend-service/agent_tools.py

from langchain_core.tools import tool

@tool
def agent_sql_tool(query: str) -> str:
    """Executes a SQL query against the enterprise database for agent workflows."""
    # Isolated logic or direct connector execution
    return f"DB Query Executed: '{query}' -> [Row 1: Node_ID=102, Status=ONLINE, Load=42%]"

@tool
def agent_retrieval_tool(search_term: str) -> str:
    """Searches documentation and system policies for operational guidelines."""
    return f"Policy Search: '{search_term}' -> [Doc: Standard policy allows automated node restart if load < 80%]"

@tool
def agent_action_tool(action_details: str) -> str:
    """Executes a critical system action (e.g., node restart, config update)."""
    return f"Action Executed: Successfully processed '{action_details}'"

agent_tools_list = [agent_sql_tool, agent_retrieval_tool, agent_action_tool]