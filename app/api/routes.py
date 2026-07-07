import os
import logging
from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.responses import FileResponse, HTMLResponse
from app.models.request import AgentRequest
from app.models.response import AgentResponse, Task
from app.services.llm import LLMService
from app.services.docx_generator import DocxGenerator
from app.agents.planner import PlannerAgent
from app.agents.executor import ExecutorAgent
from app.agents.reviewer import ReviewerAgent

logger = logging.getLogger("fluid_agent")
router = APIRouter()

# Directories
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "generated_docs")

# Initialize shared LLM service
llm_service = LLMService()

@router.post("/agent", response_model=AgentResponse)
async def run_agent(payload: AgentRequest, request: Request):
    """
    POST /agent endpoint that coordinates the autonomous agent workflow:
    Planning -> Execution -> Review/Reflection -> Revision (if needed) -> Docx Generation.
    """
    user_request = payload.request
    logger.info(f"API: Received request: '{user_request}'")
    
    try:
        # 1. PLAN PHASE
        planner = PlannerAgent(llm_service)
        plan = await planner.create_plan(user_request)
        
        doc_type = plan.get("document_type", "Business Report")
        assumptions = plan.get("assumptions", [])
        tasks_raw = plan.get("tasks", [])
        
        if not tasks_raw:
            raise HTTPException(status_code=500, detail="Failed to generate document tasks plan.")
            
        # Convert raw tasks to dictionary items with pending status
        tasks = []
        for t in tasks_raw:
            tasks.append({
                "id": t.get("id"),
                "title": t.get("title"),
                "description": t.get("description"),
                "status": "pending",
                "result": None
            })
            
        # 2. EXECUTE PHASE & REFLECTION LOOP (Mandatory Engineering Improvement)
        executor = ExecutorAgent(llm_service)
        reviewer = ReviewerAgent(llm_service)
        
        max_retries = 2
        retry_count = 0
        feedback = ""
        approved = False
        rating = 5
        review_notes = ""
        
        while retry_count <= max_retries:
            if retry_count > 0:
                logger.info(f"API: Review failed. Starting Revision Attempt {retry_count} using feedback...")
                
            # Run execution
            tasks = await executor.execute_all(
                user_request=user_request,
                doc_type=doc_type,
                assumptions=assumptions,
                tasks=tasks,
                feedback=feedback
            )
            
            # Run self-check reflection
            review_result = await reviewer.review_document(
                user_request=user_request,
                doc_type=doc_type,
                tasks=tasks
            )
            
            approved = review_result.get("approved", False)
            rating = review_result.get("rating", 5)
            review_notes = review_result.get("feedback", "")
            
            if approved:
                logger.info("API: Self-check approved the document draft.")
                break
            else:
                # If not approved, feed feedback back to the executor for revision
                feedback = review_notes
                retry_count += 1
                
        if not approved:
            logger.warning("API: Document finalized without meeting all review quality thresholds, maximum retries exceeded.")
            
        # 3. GENERATE DOCX PHASE
        filename = DocxGenerator.create_document(
            user_request=user_request,
            doc_type=doc_type,
            assumptions=assumptions,
            tasks=tasks,
            output_dir=OUTPUT_DIR
        )
            
        # Build API Response
        response_tasks = []
        for t in tasks:
            raw_id = t.get("id")
            task_id = 0
            if raw_id is not None:
                try:
                    task_id = int(raw_id)
                except (ValueError, TypeError):
                    import re
                    digits = re.findall(r'\d+', str(raw_id))
                    task_id = int(digits[0]) if digits else 0
            response_tasks.append(
                Task(
                    id=task_id,
                    title=str(t.get("title") or "Untitled Section"),
                    description=str(t.get("description") or ""),
                    status=str(t.get("status") or "pending"),
                    result=t.get("result")
                )
            )

        
        download_url = f"/agent/download/{filename}"
        
        return AgentResponse(
            request=user_request,
            document_type=doc_type,
            assumptions=assumptions,
            tasks=response_tasks,
            review_notes=review_notes,
            approved=approved,
            rating=rating,
            docx_file=filename,
            download_url=download_url
        )
    except Exception as e:
        logger.error(f"API: Error during agent run: {e}")
        raise HTTPException(
            status_code=400,
            detail=f"Agent workflow failed. Reason: {str(e)}"
        )



@router.get("/agent/download/{filename}", response_class=HTMLResponse)
async def download_file(filename: str, direct: bool = False):
    """
    GET /download/{filename} endpoint to securely download a generated document.
    Includes verification against path-traversal attacks.
    """
    safe_path = os.path.abspath(os.path.join(OUTPUT_DIR, filename))
    base_abs = os.path.abspath(OUTPUT_DIR)
    
    # Path traversal validation
    if not safe_path.startswith(base_abs):
        logger.error(f"API: Unauthorized download path attempted: {filename}")
        raise HTTPException(status_code=403, detail="Access denied")
        
    if not os.path.exists(safe_path):
        logger.error(f"API: File not found: {safe_path}")
        raise HTTPException(status_code=404, detail="File not found")
        
    if direct:
        return FileResponse(
            path=safe_path, 
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename=filename
        )
        
    # Return a stylized HTML page with a direct download button
    direct_link = f"/agent/download/{filename}?direct=true"
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Download Document</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background-color: #F0F4F8;
                color: #333333;
                display: flex;
                align-items: center;
                justify-content: center;
                height: 100vh;
                margin: 0;
            }}
            .card {{
                background: #FFFFFF;
                padding: 40px;
                border-radius: 12px;
                box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
                text-align: center;
                max-width: 450px;
                width: 100%;
            }}
            h2 {{
                color: #1B365D;
                margin-top: 0;
                font-size: 24px;
            }}
            p {{
                font-size: 15px;
                color: #666666;
                margin-bottom: 30px;
                line-height: 1.5;
            }}
            .btn {{
                display: inline-block;
                background-color: #1B365D;
                color: #FFFFFF;
                text-decoration: none;
                padding: 14px 28px;
                font-size: 16px;
                font-weight: 600;
                border-radius: 6px;
                transition: background-color 0.2s, transform 0.1s;
            }}
            .btn:hover {{
                background-color: #4A779D;
            }}
            .btn:active {{
                transform: scale(0.98);
            }}
            .meta {{
                margin-top: 25px;
                font-size: 12px;
                color: #999999;
                border-top: 1px solid #EEEEEE;
                padding-top: 15px;
            }}
        </style>
    </head>
    <body>
        <div class="card">
            <h2>Your Document is Ready!</h2>
            <p>Click the button below to download and view your professionally generated Word document.</p>
            <a href="{direct_link}" class="btn">Download Document</a>
            <div class="meta">
                File: {filename}
            </div>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)
