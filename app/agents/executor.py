import logging
from typing import Dict, Any, List
from app.services.llm import LLMService
from app.prompts.executor_prompt import SYSTEM_PROMPT, get_executor_prompt

logger = logging.getLogger("fluid_agent")

class ExecutorAgent:
    def __init__(self, llm_service: LLMService):
        self.llm = llm_service

    async def execute_task(
        self, 
        user_request: str, 
        doc_type: str, 
        assumptions: List[str], 
        task: Dict[str, Any], 
        previous_sections: List[Dict[str, Any]], 
        feedback: str = ""
    ) -> str:
        """
        Executes a single task to write a specific section of the document.
        """
        task_title = task.get("title")
        if not isinstance(task_title, str):
            task_title = ""
            
        task_desc = task.get("description")
        if not isinstance(task_desc, str):
            task_desc = ""

        logger.info(f"ExecutorAgent: Generating content for section: '{task_title}'")
        
        # Compile previous content to feed as context for coherence
        previous_content_list = []
        for sect in previous_sections:
            if sect.get("result"):
                previous_content_list.append(f"## {sect.get('title')}\n{sect.get('result')}")
        previous_content = "\n\n".join(previous_content_list)
        
        prompt = get_executor_prompt(
            user_request=user_request,
            doc_type=doc_type,
            assumptions=assumptions,
            task_title=task_title,
            task_desc=task_desc,
            previous_content=previous_content,
            feedback=feedback
        )
        
        try:
            section_content = await self.llm.generate(
                prompt=prompt,
                system_instruction=SYSTEM_PROMPT,
                response_json=False
            )
            logger.info(f"ExecutorAgent: Section '{task_title}' completed. Length: {len(section_content)} characters")
            return section_content.strip()
        except Exception as e:
            logger.error(f"ExecutorAgent error writing '{task_title}': {e}")
            raise e

            
    async def execute_all(
        self, 
        user_request: str, 
        doc_type: str, 
        assumptions: List[str], 
        tasks: List[Dict[str, Any]], 
        feedback: str = ""
    ) -> List[Dict[str, Any]]:
        """
        Iterates over all tasks, running them in sequence to compile the document.
        """
        executed_tasks = []
        
        for task in tasks:
            # Update status
            task["status"] = "executing"
            
            result = await self.execute_task(
                user_request=user_request,
                doc_type=doc_type,
                assumptions=assumptions,
                task=task,
                previous_sections=executed_tasks,
                feedback=feedback
            )
            
            task["result"] = result
            task["status"] = "completed"
            
            executed_tasks.append(task)
            
        return executed_tasks
