# backend-service/agent_api.py

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from langchain_core.messages import HumanMessage
from langgraph.types import Command
from agent_orchestration import agent_workflow

agent_router = APIRouter(prefix="/agent", tags=["Module 6: Agentic Workflow"])

class StartAgentRequest(BaseModel):
    thread_id: str
    prompt: str

class ResumeAgentRequest(BaseModel):
    thread_id: str
    approved: bool

@agent_router.post("/run")
def run_agent(payload: StartAgentRequest):
    config = {"configurable": {"thread_id": payload.thread_id}}
    initial_state = {
        "messages": [HumanMessage(content=payload.prompt)],
        "plan": [], "current_step": 0, "confidence_score": 0.0, "error_log": [], "final_output": ""
    }
    
    events = list(agent_workflow.stream(initial_state, config, stream_mode="values"))
    snapshot = agent_workflow.get_state(config)
    
    is_paused = bool(snapshot.next)
    interrupt_info = snapshot.tasks[0].interrupts if is_paused and snapshot.tasks else None
    
    return {
        "status": "paused_for_approval" if is_paused else "completed",
        "interrupt": interrupt_info,
        "history": [m.content for m in events[-1]["messages"] if hasattr(m, "content")]
    }

@agent_router.post("/resume")
def resume_agent(payload: ResumeAgentRequest):
    config = {"configurable": {"thread_id": payload.thread_id}}
    
    resumed_events = list(agent_workflow.stream(
        Command(resume={"approved": payload.approved}),
        config,
        stream_mode="values"
    ))
    snapshot = agent_workflow.get_state(config)
    
    return {
        "status": "completed" if not snapshot.next else "paused",
        "history": [m.content for m in resumed_events[-1]["messages"] if hasattr(m, "content")]
    }