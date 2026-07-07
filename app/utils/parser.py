import re
import json
import logging
from typing import Any, Union, Dict, List

logger = logging.getLogger("fluid_agent")

def extract_json(text: str) -> Union[Dict[str, Any], List[Any]]:
    """
    Extracts and parses a JSON object or list from a potentially messy text block
    returned by an LLM (e.g., text containing markdown formatting, leading/trailing explanations).
    """
    text_stripped = text.strip()
    
    # 1. Try direct parsing first
    try:
        return json.loads(text_stripped)
    except json.JSONDecodeError:
        pass

    # 2. Try to find content within markdown blocks: ```json ... ``` or ``` ... ```
    pattern = r"```(?:json)?\s*([\s\S]*?)\s*```"
    match = re.search(pattern, text_stripped)
    if match:
        json_content = match.group(1).strip()
        try:
            return json.loads(json_content)
        except json.JSONDecodeError:
            pass

    # 3. Try to locate the outermost braces {} or brackets []
    brace_match = re.search(r"(\{[\s\S]*\})", text_stripped)
    if brace_match:
        try:
            return json.loads(brace_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    bracket_match = re.search(r"(\[[\s\S]*\])", text_stripped)
    if bracket_match:
        try:
            return json.loads(bracket_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    logger.error(f"Failed to parse JSON from text: {text}")
    raise ValueError(f"Could not parse valid JSON from text: {text[:100]}...")
