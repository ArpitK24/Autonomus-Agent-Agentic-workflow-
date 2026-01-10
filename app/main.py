from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from langchain_core.messages import HumanMessage
from app.core.config import get_settings
from app.agent.graph import app_graph

settings = get_settings()

from app.core.database import init_db
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

class TestRequest(BaseModel):
    url: str
    goal: str

@app.post(f"{settings.API_V1_STR}/run-test")
async def run_test(request: TestRequest):
    """Triggers the autonomous QA agent."""
    
    # Create Test Run Record
    from app.core.database import AsyncSessionLocal
    from app.models.db import TestRun
    
    async with AsyncSessionLocal() as session:
        run_record = TestRun(url=request.url, goal=request.goal, status="running")
        session.add(run_record)
        await session.commit()
        await session.refresh(run_record)
        run_id = run_record.id

    initial_state = {
        "messages": [HumanMessage(content=f"Goal: {request.goal}")],
        "url": request.url,
        "goal": request.goal,
        "current_step": "start",
        "status": "active",
        "run_id": run_id
    }
    
    # Run the graph
    try:
        final_state = await app_graph.ainvoke(initial_state)
        
        # Update Run Record
        from datetime import datetime
        async with AsyncSessionLocal() as session:
            from sqlalchemy import select
            result = await session.execute(select(TestRun).where(TestRun.id == run_id))
            run_record = result.scalar_one_or_none()
            if run_record:
                run_record.status = "completed" if final_state.get("status") == "done" else "failed"
                run_record.completed_at = datetime.utcnow()
                await session.commit()
            
        return {
            "status": run_record.status if run_record else "completed", 
            "result": final_state.get("messages")[-1].content,
            "final_state": {
                "status": final_state.get("status"),
                "goal": final_state.get("goal"),
                "url": final_state.get("url")
            },
            "run_id": run_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
async def root():
    return {"message": "Welcome to the Autonomous QA Agent"}

@app.get("/health")
async def health_check():
    return {"status": "ok"}
