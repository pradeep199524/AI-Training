from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from agents.agent_orchestration import report_workflow

agent_router = APIRouter(prefix="/agent", tags=["Module 6: Agentic Report Generation"])

class ReportRequest(BaseModel):
    prompt: str

class ReportResponse(BaseModel):
    title: str
    executive_summary: str
    key_metrics: List[str]
    policy_compliance: str
    recommended_action: str

@agent_router.post("/generate_report", response_model=ReportResponse)
def generate_report_endpoint(payload: ReportRequest):
    try:
        initial_state = {
            "user_query": payload.prompt,
            "sql_data": None,
            "retrieved_docs": None,
            "final_report": None
        }
        
        # Execute the multi-agent graph
        graph_result = report_workflow.invoke(initial_state)
        final_report = graph_result.get("final_report")
        
        if not final_report:
            raise HTTPException(status_code=500, detail="Multi-agent report generation failed.")
            
        return {
            "title": final_report.title,
            "executive_summary": final_report.executive_summary,
            "key_metrics": final_report.key_metrics,
            "policy_compliance": final_report.policy_compliance,
            "recommended_action": final_report.recommended_action
        }
        
    except Exception as e:
        print(f"[API ERROR]: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))