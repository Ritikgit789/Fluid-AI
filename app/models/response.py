from pydantic import BaseModel, Field
from typing import List, Optional

class Task(BaseModel):
    id: int = Field(..., description="Unique ID of the task")
    title: str = Field(..., description="Brief title of the task/section")
    description: str = Field(..., description="Detailed description of what content this section should cover")
    status: str = Field("pending", description="Status of the task (pending, executing, completed, failed)")
    result: Optional[str] = Field(None, description="The content generated for this section in Markdown format")

class AgentResponse(BaseModel):
    request: str = Field(..., description="Original user request")
    document_type: str = Field(..., description="Detected document type (e.g. business report, proposal)")
    assumptions: List[str] = Field(default=[], description="Assumptions made by the agent to handle ambiguity")
    tasks: List[Task] = Field(..., description="The planned execution steps/tasks")
    review_notes: str = Field(..., description="Feedback/comments from the reflection/reviewer agent")
    approved: bool = Field(..., description="Whether the document was successfully approved by the reviewer")
    rating: int = Field(..., description="The score/rating given by the reviewer (1-10)")
    docx_file: str = Field(..., description="Name of the generated Word document file")
    download_url: str = Field(..., description="URL path to download the generated file")
