import logging
from typing import Dict, Any, List
from app.services.llm import LLMService
from app.prompts.planner_prompt import SYSTEM_PROMPT, get_planner_prompt
from app.utils.parser import extract_json

logger = logging.getLogger("fluid_agent")

class PlannerAgent:
    def __init__(self, llm_service: LLMService):
        self.llm = llm_service

    async def create_plan(self, user_request: str) -> Dict[str, Any]:
        """
        Creates a structured document plan (task list) from the user request.
        """
        logger.info(f"PlannerAgent: Analyzing request and creating plan for: '{user_request}'")
        
        prompt = get_planner_prompt(user_request)
        
        try:
            response_text = await self.llm.generate(
                prompt=prompt,
                system_instruction=SYSTEM_PROMPT,
                response_json=True
            )
            
            plan = extract_json(response_text)
            if not isinstance(plan, dict):
                raise ValueError("Expected a dictionary response from LLM, but received a list or other JSON type.")
            logger.info(f"PlannerAgent: Successfully generated plan. Doc Type: {plan.get('document_type')}")
            return plan
            
        except Exception as e:
            logger.error(f"PlannerAgent error: {e}")
            raise e

