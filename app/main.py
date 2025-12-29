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
        async with AsyncSessionLocal() as session:
            # Need to fetch again or merge. 
            # Simple update for now
            pass 
            
        return {
            "status": "completed", 
            "result": final_state.get("messages")[-1].content,
            "final_state": final_state,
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
