from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from app.database import Base



class Department(Base):
    __tablename__ = "departments"
    id = Column(Integer, primary_key= True, index= True)
    name = Column(String(600),unique=True, nullable= False,)


# .................For GET /departments and POST /departments
from pydantic import BaseModel, ConfigDict, Field
class DepartmentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)

class DepartmentResponse(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)

