from pydantic import BaseModel, Field

class AgentRequest(BaseModel):
    request: str = Field(..., description="The natural language request for the document generation")
