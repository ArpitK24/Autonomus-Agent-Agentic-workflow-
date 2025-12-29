from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base

class TestRun(Base):
    __tablename__ = "test_runs"

    id = Column(Integer, primary_key=True, index=True)
    url = Column(String, index=True)
    goal = Column(String)
    status = Column(String)  # pending, running, completed, failed
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    steps = relationship("TestStep", back_populates="run", cascade="all, delete-orphan")

class TestStep(Base):
    __tablename__ = "test_steps"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(Integer, ForeignKey("test_runs.id"))
    step_number = Column(Integer)
    tool_name = Column(String, nullable=True)
    tool_args = Column(Text, nullable=True) # JSON string
    result = Column(Text, nullable=True)
    screenshot_before = Column(String, nullable=True) # Path
    screenshot_after = Column(String, nullable=True) # Path
    vision_verification = Column(Text, nullable=True) # JSON string
    created_at = Column(DateTime, default=datetime.utcnow)

    run = relationship("TestRun", back_populates="steps")
