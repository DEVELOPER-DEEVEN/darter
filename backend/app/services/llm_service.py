"""
LLM Integration Service for AI-powered command processing
"""
import os
import json
import base64
from typing import List, Optional, Dict, Any, Tuple
from PIL import Image
import io
import logging
import requests

logger = logging.getLogger(__name__)


class LLMService:
    """Service for integrating with LLM providers (Azure OpenAI, OpenAI, Ollama)"""

    def __init__(self):
        # Configuration
        self.default_provider = os.getenv("DEFAULT_LLM_PROVIDER", "cloud")
        self.fallback_provider = os.getenv("FALLBACK_LLM_PROVIDER", "local")
        
        # Azure OpenAI
        self.azure_api_key = os.getenv("AZURE_OPENAI_API_KEY")
        self.azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        self.azure_model = os.getenv("AZURE_OPENAI_MODEL", "gpt-4-vision-preview")
        self.azure_deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT")
        self.azure_api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
        
        # OpenAI
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.openai_model = os.getenv("OPENAI_MODEL", "gpt-4-vision-preview")
        
        # Ollama
        self.ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.ollama_model = os.getenv("OLLAMA_MODEL", "llava:latest")
        
        # System prompts
        self.system_prompt_action_planning = """You are WCUA - Windows Computer Use Agent.
Your role is to understand user intentions from natural language and generate precise action sequences.

You will receive:
1. A user command in natural language
2. Optional: A screenshot of the current Windows desktop (base64 encoded)

You must output a JSON array of actions. Each action must be one of:
- {"type": "click", "x": <int>, "y": <int>} - Click at screen coordinates
- {"type": "type", "text": "<string>"} - Type text
- {"type": "key", "key": "<key_name>"} - Press a single key (enter, tab, escape, backspace, etc.)
- {"type": "hotkey", "keys": ["<key1>", "<key2>"]} - Press multiple keys simultaneously (e.g., ["ctrl", "c"])
- {"type": "wait", "seconds": <float>} - Wait for specified seconds
- {"type": "screenshot"} - Capture current screen

Rules:
1. Output ONLY valid JSON array of actions
2. No explanations, no markdown, no code blocks
3. Generate the SHORTEST sequence possible to accomplish the task
4. Consider the current state of the screen if provided
5. Include error recovery steps if needed
6. Use realistic coordinates if clicking (based on typical UI layouts)

Example output:
[
  {"type": "key", "key": "win"},
  {"type": "wait", "seconds": 0.5},
  {"type": "type", "text": "notepad"},
  {"type": "wait", "seconds": 0.3},
  {"type": "key", "key": "enter"},
  {"type": "wait", "seconds": 1.0},
  {"type": "type", "text": "Hello World"},
  {"type": "screenshot"}
]"""

    async def generate_actions(
        self,
        command_text: str,
        screenshot_base64: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Tuple[List[Dict[str, Any]], str, str, int]:
        """
        Generate action sequence from command text and optional screenshot
        
        Returns: (actions, provider, model, tokens_used)
        """
        try:
            # Try default provider first
            if self.default_provider == "cloud":
                return await self._generate_with_cloud(command_text, screenshot_base64, context)
            else:
                return await self._generate_with_ollama(command_text, screenshot_base64, context)
        except Exception as e:
            logger.warning(f"Default provider failed: {e}, trying fallback")
            
            # Try fallback provider
            try:
                if self.fallback_provider == "cloud":
                    return await self._generate_with_cloud(command_text, screenshot_base64, context)
                else:
                    return await self._generate_with_ollama(command_text, screenshot_base64, context)
            except Exception as fallback_error:
                logger.error(f"Both providers failed: {fallback_error}")
                raise

    async def _generate_with_cloud(
        self,
        command_text: str,
        screenshot_base64: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Tuple[List[Dict[str, Any]], str, str, int]:
        """Generate actions using Azure OpenAI or OpenAI"""
        # Prepare messages
        messages = [
            {"role": "system", "content": self.system_prompt_action_planning}
        ]
        
        # Build user message
        user_content = f"User Command: {command_text}"
        
        if context:
            user_content += f"\n\nContext: {json.dumps(context)}"
        
        if screenshot_base64:
            # Multi-modal message with image
            messages.append({
                "role": "user",
                "content": [
                    {"type": "text", "text": user_content},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{screenshot_base64}"
                        }
                    }
                ]
            })
        else:
            messages.append({"role": "user", "content": user_content})
        
        # Try Azure OpenAI first
        if self.azure_api_key and self.azure_endpoint:
            try:
                return await self._call_azure_openai(messages)
            except Exception as e:
                logger.warning(f"Azure OpenAI failed: {e}")
        
        # Fall back to OpenAI
        if self.openai_api_key:
            return await self._call_openai(messages)
        
        raise ValueError("No cloud LLM provider configured")

    async def _call_azure_openai(self, messages: List[Dict]) -> Tuple[List[Dict[str, Any]], str, str, int]:
        """Call Azure OpenAI API"""
        import openai
        from openai import AzureOpenAI
        
        client = AzureOpenAI(
            api_key=self.azure_api_key,
            api_version=self.azure_api_version,
            azure_endpoint=self.azure_endpoint
        )
        
        response = client.chat.completions.create(
            model=self.azure_deployment,
            messages=messages,
            temperature=0.1,
            max_tokens=2000
        )
        
        content = response.choices[0].message.content
        tokens_used = response.usage.total_tokens
        
        # Parse JSON response
        actions = self._parse_actions(content)
        
        return actions, "azure_openai", self.azure_model, tokens_used

    async def _call_openai(self, messages: List[Dict]) -> Tuple[List[Dict[str, Any]], str, str, int]:
        """Call OpenAI API"""
        import openai
        
        client = openai.OpenAI(api_key=self.openai_api_key)
        
        response = client.chat.completions.create(
            model=self.openai_model,
            messages=messages,
            temperature=0.1,
            max_tokens=2000
        )
        
        content = response.choices[0].message.content
        tokens_used = response.usage.total_tokens
        
        # Parse JSON response
        actions = self._parse_actions(content)
        
        return actions, "openai", self.openai_model, tokens_used

    async def _generate_with_ollama(
        self,
        command_text: str,
        screenshot_base64: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Tuple[List[Dict[str, Any]], str, str, int]:
        """Generate actions using Ollama (local LLM)"""
        url = f"{self.ollama_base_url}/api/generate"
        
        # Build prompt
        prompt = f"{self.system_prompt_action_planning}\n\nUser Command: {command_text}"
        
        if context:
            prompt += f"\n\nContext: {json.dumps(context)}"
        
        payload = {
            "model": self.ollama_model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.1,
                "num_predict": 2000
            }
        }
        
        # Add image if provided
        if screenshot_base64:
            payload["images"] = [screenshot_base64]
        
        # Make request
        response = requests.post(url, json=payload, timeout=300)
        response.raise_for_status()
        
        result = response.json()
        content = result.get("response", "")
        
        # Parse actions
        actions = self._parse_actions(content)
        
        # Estimate tokens (rough approximation)
        tokens_used = len(prompt.split()) + len(content.split())
        
        return actions, "ollama", self.ollama_model, tokens_used

    def _parse_actions(self, content: str) -> List[Dict[str, Any]]:
        """Parse actions from LLM response"""
        # Remove markdown code blocks if present
        content = content.strip()
        
        if content.startswith("```"):
            # Remove ```json or ```
            lines = content.split("\n")
            content = "\n".join(lines[1:-1])
        
        # Parse JSON
        try:
            actions = json.loads(content)
            
            if not isinstance(actions, list):
                raise ValueError("Actions must be a list")
            
            # Validate actions
            for action in actions:
                if not isinstance(action, dict):
                    raise ValueError("Each action must be a dictionary")
                
                if "type" not in action:
                    raise ValueError("Each action must have a 'type' field")
                
                action_type = action["type"]
                
                # Validate required fields for each action type
                if action_type == "click":
                    if "x" not in action or "y" not in action:
                        raise ValueError("Click action requires 'x' and 'y' fields")
                elif action_type == "type":
                    if "text" not in action:
                        raise ValueError("Type action requires 'text' field")
                elif action_type == "key":
                    if "key" not in action:
                        raise ValueError("Key action requires 'key' field")
                elif action_type == "hotkey":
                    if "keys" not in action:
                        raise ValueError("Hotkey action requires 'keys' field")
                elif action_type == "wait":
                    if "seconds" not in action:
                        raise ValueError("Wait action requires 'seconds' field")
                elif action_type == "screenshot":
                    pass  # No additional fields required
                else:
                    raise ValueError(f"Unknown action type: {action_type}")
            
            return actions
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse actions JSON: {e}\nContent: {content}")
            raise ValueError(f"Invalid JSON response from LLM: {e}")

    async def analyze_screen(self, screenshot_base64: str) -> Dict[str, Any]:
        """Analyze screenshot and return insights"""
        system_prompt = """You are a screen analysis assistant. 
Analyze the provided screenshot and identify:
1. Current application or window
2. Visible UI elements (buttons, text fields, menus, etc.)
3. Current state of the application
4. Any error messages or notifications

Return a JSON object with the analysis."""

        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Analyze this screenshot:"},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{screenshot_base64}"
                        }
                    }
                ]
            }
        ]
        
        try:
            if self.default_provider == "cloud":
                if self.azure_api_key:
                    import openai
                    from openai import AzureOpenAI
                    
                    client = AzureOpenAI(
                        api_key=self.azure_api_key,
                        api_version=self.azure_api_version,
                        azure_endpoint=self.azure_endpoint
                    )
                    
                    response = client.chat.completions.create(
                        model=self.azure_deployment,
                        messages=messages,
                        temperature=0.3,
                        max_tokens=1000
                    )
                    
                    content = response.choices[0].message.content
                    return json.loads(content)
        except Exception as e:
            logger.error(f"Screen analysis failed: {e}")
            return {"error": str(e)}
