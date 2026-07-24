# backend-service/agent_orchestration.py

import os
import operator
from typing import Annotated, List, Literal, TypedDict, Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langgraph.graph import END, StateGraph
from langgraph.types import Command, interrupt
from langgraph.checkpoint.memory import MemorySaver

from agent_tools import agent_sql_tool, agent_retrieval_tool, agent_action_tool

# 1. Independent LM Studio Client for Agentic AI
agent_llm = ChatOpenAI(
    base_url=os.getenv("AGENT_LLM_BASE_URL", "http://localhost:1234/v1"),
    api_key=os.getenv("AGENT_LLM_API_KEY", "lm-studio"),
    model=os.getenv("AGENT_LLM_MODEL", "meta-llama-3.1-8b-instruct"),
    temperature=0.0
)

# 2. Checkpointer for managing paused threads
agent_memory = MemorySaver()

# 3. Graph State Schema
class AgentGraphState(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]
    plan: List[str]
    current_step: int
    confidence_score: float
    error_log: List[str]
    final_output: str

# 4. Planner Node
def planner_node(state: AgentGraphState) -> Dict[str, Any]:
    return {
        "plan": [
            "Query system state via SQL tool",
            "Retrieve operational policy for node restart",
            "Execute system action to restart target node"
        ],
        "current_step": 0,
        "confidence_score": 0.70,  # Low confidence triggers HITL on critical step
        "error_log": []
    }

# 5. Supervisor Router Node
def supervisor_node(state: AgentGraphState) -> Command[Literal["worker_node", "human_approval_node", "error_node"]]:
    current_step = state["current_step"]
    plan = state["plan"]
    
    if len(state["error_log"]) >= 3:
        return Command(goto="error_node")
    if current_step >= len(plan):
        return Command(goto=END)
        
    # Route to Human Approval if confidence is low on action execution step
    if state["confidence_score"] < 0.85 and "execute" in plan[current_step].lower():
        return Command(goto="human_approval_node")
        
    return Command(goto="worker_node")

# 6. Worker Execution Node
def worker_node(state: AgentGraphState) -> Dict[str, Any]:
    step = state["current_step"]
    task = state["plan"][step]
    
    if "sql" in task.lower():
        res = agent_sql_tool.invoke("SELECT * FROM nodes WHERE id=102")
    elif "policy" in task.lower():
        res = agent_retrieval_tool.invoke("node restart guidelines")
    else:
        res = agent_action_tool.invoke("Restart Node #102")
        
    return {
        "messages": [AIMessage(content=f"Step {step + 1} ('{task}') Completed -> Output: {res}")],
        "current_step": step + 1
    }

# 7. Human-in-the-Loop Node
def human_approval_node(state: AgentGraphState) -> Dict[str, Any]:
    step = state["current_step"]
    task = state["plan"][step]
    
    # Pauses thread and waits for external approval API
    approval = interrupt({
        "question": f"Approval required for step {step + 1}: '{task}'",
        "current_step": step
    })
    
    if approval.get("approved", False):
        return {
            "messages": [AIMessage(content="Supervisor approved execution. Continuing workflow...")],
            "confidence_score": 0.95
        }
    else:
        return {
            "messages": [AIMessage(content="Supervisor rejected execution.")],
            "error_log": ["Action explicitly denied by user."]
        }

# 8. Error Exit Node
def error_node(state: AgentGraphState) -> Dict[str, Any]:
    return {"final_output": "Agent workflow terminated safely due to error or rejection."}

# 9. Build and Compile Graph
builder = StateGraph(AgentGraphState)
builder.add_node("planner", planner_node)
builder.add_node("supervisor", supervisor_node)
builder.add_node("worker_node", worker_node)
builder.add_node("human_approval_node", human_approval_node)
builder.add_node("error_node", error_node)

builder.set_entry_point("planner")
builder.add_edge("planner", "supervisor")
builder.add_edge("worker_node", "supervisor")
builder.add_edge("human_approval_node", "supervisor")

agent_workflow = builder.compile(checkpointer=agent_memory)