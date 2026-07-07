import os
import json
import logging
import httpx
from typing import Optional, Dict, Any

logger = logging.getLogger("fluid_agent")

class LLMService:
    def __init__(self):
        pass

    async def generate(
        self, 
        prompt: str, 
        system_instruction: Optional[str] = None, 
        response_json: bool = False
    ) -> str:
        """
        Generates content from the Gemini API.
        """
        # Load API keys dynamically from environment to handle hot-reloads and process restarts
        gemini_key = os.getenv("GEMINI_API_KEY")
        if gemini_key:
            gemini_key = gemini_key.strip('"' + "'")
            if gemini_key == "your_gemini_api_key_here" or not gemini_key:
                gemini_key = None
                
        if not gemini_key:
            raise RuntimeError("GEMINI_API_KEY environment variable is not configured. Please set it in your .env file.")
            
        self.gemini_key = gemini_key
        return await self._generate_gemini(prompt, system_instruction, response_json)


    async def _generate_gemini(
        self, 
        prompt: str, 
        system_instruction: Optional[str], 
        response_json: bool
    ) -> str:
        # Use gemini-2.5-flash as default free-tier model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={self.gemini_key}"
        
        headers = {"Content-Type": "application/json"}
        
        # Build contents
        contents = [{
            "role": "user",
            "parts": [{"text": prompt}]
        }]
        
        payload: Dict[str, Any] = {
            "contents": contents
        }
        
        # Add system instruction if provided
        if system_instruction:
            payload["systemInstruction"] = {
                "parts": [{"text": system_instruction}]
            }
            
        # Configure JSON response formatting
        if response_json:
            payload["generationConfig"] = {
                "responseMimeType": "application/json"
            }
            
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                
                # Extract text
                candidates = data.get("candidates", [])
                if not candidates:
                    raise ValueError("No candidates returned from Gemini API")
                
                text = candidates[0]["content"]["parts"][0]["text"]
                return text
        except Exception as e:
            logger.error(f"Gemini generation error: {e}")
            raise RuntimeError(f"Failed to generate text from Gemini API. Error: {e}")
