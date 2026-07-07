import logging
from typing import Dict, Any, List
from app.services.llm import LLMService
from app.prompts.reviewer_prompt import SYSTEM_PROMPT, get_reviewer_prompt
from app.utils.parser import extract_json

logger = logging.getLogger("fluid_agent")

class ReviewerAgent:
    def __init__(self, llm_service: LLMService):
        self.llm = llm_service

    async def review_document(
        self, 
        user_request: str, 
        doc_type: str, 
        tasks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Runs reflection and self-checking on the compiled draft of the document.
        """
        logger.info("ReviewerAgent: Compiling document content for review")
        
        # Compile all section contents into one document text block
        compiled_content_list = []
        for task in tasks:
            title = task.get("title", "")
            result = task.get("result", "")
            compiled_content_list.append(f"# {title}\n\n{result}")
            
        compiled_document = "\n\n".join(compiled_content_list)
        
        prompt = get_reviewer_prompt(user_request, doc_type, compiled_document)
        
        try:
            response_text = await self.llm.generate(
                prompt=prompt,
                system_instruction=SYSTEM_PROMPT,
                response_json=True
            )
            
            review_result = extract_json(response_text)
            if not isinstance(review_result, dict):
                raise ValueError("Expected a dictionary response from LLM, but received a list or other JSON type.")
            logger.info(f"ReviewerAgent: Self-check complete. Approved: {review_result.get('approved')}. Rating: {review_result.get('rating')}/10")
            return review_result
            
        except Exception as e:
            logger.error(f"ReviewerAgent error: {e}")
            raise e

