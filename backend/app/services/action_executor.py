"""
Action Executor Service for Windows automation
"""
import asyncio
import base64
from typing import Dict, Any, Optional, List
from PIL import ImageGrab, Image
import io
import logging
import pyautogui
import keyboard as kb
from datetime import datetime

logger = logging.getLogger(__name__)

# Configure PyAutoGUI
pyautogui.PAUSE = 0.5  # Default pause between actions
pyautogui.FAILSAFE = True  # Move mouse to corner to abort


class ActionExecutor:
    """Service for executing automation actions on Windows"""

    def __init__(self):
        self.screenshots: List[str] = []
        self.execution_log: List[Dict[str, Any]] = []

    async def execute_actions(
        self,
        actions: List[Dict[str, Any]],
        delay: float = 0.5
    ) -> Dict[str, Any]:
        """
        Execute a sequence of actions
        
        Returns: {
            "success": bool,
            "completed_actions": int,
            "screenshots": List[str],
            "error": Optional[str],
            "execution_log": List[Dict]
        }
        """
        self.screenshots = []
        self.execution_log = []
        
        total_actions = len(actions)
        completed = 0
        
        try:
            for idx, action in enumerate(actions):
                logger.info(f"Executing action {idx + 1}/{total_actions}: {action}")
                
                start_time = datetime.utcnow()
                
                try:
                    await self._execute_single_action(action)
                    
                    # Log success
                    self.execution_log.append({
                        "index": idx,
                        "action": action,
                        "status": "success",
                        "duration": (datetime.utcnow() - start_time).total_seconds()
                    })
                    
                    completed += 1
                    
                except Exception as action_error:
                    logger.error(f"Action {idx} failed: {action_error}")
                    
                    # Log failure
                    self.execution_log.append({
                        "index": idx,
                        "action": action,
                        "status": "failed",
                        "error": str(action_error),
                        "duration": (datetime.utcnow() - start_time).total_seconds()
                    })
                    
                    raise  # Re-raise to stop execution
                
                # Small delay between actions
                await asyncio.sleep(delay)
            
            return {
                "success": True,
                "completed_actions": completed,
                "total_actions": total_actions,
                "screenshots": self.screenshots,
                "execution_log": self.execution_log
            }
            
        except Exception as e:
            logger.error(f"Action execution failed: {e}")
            
            return {
                "success": False,
                "completed_actions": completed,
                "total_actions": total_actions,
                "screenshots": self.screenshots,
                "error": str(e),
                "execution_log": self.execution_log
            }

    async def _execute_single_action(self, action: Dict[str, Any]):
        """Execute a single action"""
        action_type = action.get("type")
        
        if action_type == "click":
            await self._action_click(action["x"], action["y"])
        
        elif action_type == "type":
            await self._action_type(action["text"])
        
        elif action_type == "key":
            await self._action_key(action["key"])
        
        elif action_type == "hotkey":
            await self._action_hotkey(action["keys"])
        
        elif action_type == "wait":
            await self._action_wait(action["seconds"])
        
        elif action_type == "screenshot":
            await self._action_screenshot()
        
        else:
            raise ValueError(f"Unknown action type: {action_type}")

    async def _action_click(self, x: int, y: int, duration: float = 0.1):
        """Click at specific coordinates with validation"""
        # Validate coordinates are within screen bounds
        screen_width, screen_height = pyautogui.size()
        
        if not (0 <= x <= screen_width):
            raise ValueError(f"X coordinate {x} out of bounds (0-{screen_width})")
        
        if not (0 <= y <= screen_height):
            raise ValueError(f"Y coordinate {y} out of bounds (0-{screen_height})")
        
        # Validate duration
        if duration < 0 or duration > 5:
            raise ValueError(f"Invalid duration: {duration}. Must be between 0 and 5 seconds")
        
        logger.debug(f"Clicking at ({x}, {y})")
        
        # Move to position and click
        await asyncio.to_thread(pyautogui.click, x, y, duration=duration)
        
        # Small delay after click
        await asyncio.sleep(0.3)

    async def _action_type(self, text: str, interval: float = 0.05):
        """Type text with validation"""
        # Validate text length to prevent abuse
        if len(text) > 10000:
            raise ValueError(f"Text too long: {len(text)} characters (max 10000)")
        
        if interval < 0 or interval > 1:
            raise ValueError(f"Invalid interval: {interval}. Must be between 0 and 1")
        
        logger.debug(f"Typing text: {text[:50]}...")
        
        # Type text with small interval between characters
        await asyncio.to_thread(pyautogui.write, text, interval=interval)
        
        # Small delay after typing
        await asyncio.sleep(0.3)

    async def _action_key(self, key: str):
        """Press a single key"""
        logger.debug(f"Pressing key: {key}")
        
        # Map common key names
        key_mapping = {
            "enter": "enter",
            "return": "enter",
            "tab": "tab",
            "escape": "esc",
            "esc": "esc",
            "backspace": "backspace",
            "delete": "delete",
            "space": "space",
            "up": "up",
            "down": "down",
            "left": "left",
            "right": "right",
            "home": "home",
            "end": "end",
            "pageup": "pageup",
            "pagedown": "pagedown",
            "win": "win",
            "windows": "win"
        }
        
        key_to_press = key_mapping.get(key.lower(), key)
        
        await asyncio.to_thread(pyautogui.press, key_to_press)
        
        # Small delay after key press
        await asyncio.sleep(0.2)

    async def _action_hotkey(self, keys: List[str]):
        """Press multiple keys simultaneously (hotkey)"""
        logger.debug(f"Pressing hotkey: {'+'.join(keys)}")
        
        # Map keys
        key_mapping = {
            "ctrl": "ctrl",
            "control": "ctrl",
            "alt": "alt",
            "shift": "shift",
            "win": "win",
            "windows": "win",
            "cmd": "win",  # Mac compatibility
            "command": "win"
        }
        
        mapped_keys = [key_mapping.get(k.lower(), k) for k in keys]
        
        await asyncio.to_thread(pyautogui.hotkey, *mapped_keys)
        
        # Small delay after hotkey
        await asyncio.sleep(0.3)

    async def _action_wait(self, seconds: float):
        """Wait for specified seconds"""
        logger.debug(f"Waiting for {seconds} seconds")
        await asyncio.sleep(seconds)

    async def _action_screenshot(self) -> str:
        """Capture screenshot and return as base64"""
        logger.debug("Capturing screenshot")
        
        # Capture screenshot
        screenshot = await asyncio.to_thread(ImageGrab.grab)
        
        # Resize if too large (max 1920x1080)
        max_width = int(os.getenv("SCREENSHOT_MAX_WIDTH", "1920"))
        max_height = int(os.getenv("SCREENSHOT_MAX_HEIGHT", "1080"))
        
        if screenshot.width > max_width or screenshot.height > max_height:
            screenshot.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
        
        # Convert to base64
        buffered = io.BytesIO()
        quality = int(os.getenv("SCREENSHOT_QUALITY", "85"))
        screenshot.save(buffered, format="PNG", optimize=True, quality=quality)
        screenshot_base64 = base64.b64encode(buffered.getvalue()).decode()
        
        # Store screenshot
        self.screenshots.append(screenshot_base64)
        
        return screenshot_base64

    async def capture_screen(self) -> str:
        """Capture current screen and return as base64"""
        return await self._action_screenshot()

    async def get_screen_size(self) -> tuple[int, int]:
        """Get screen resolution"""
        size = await asyncio.to_thread(pyautogui.size)
        return size.width, size.height

    async def move_mouse(self, x: int, y: int, duration: float = 0.5):
        """Move mouse to position without clicking"""
        await asyncio.to_thread(pyautogui.moveTo, x, y, duration=duration)

    async def scroll(self, clicks: int):
        """Scroll up (positive) or down (negative)"""
        await asyncio.to_thread(pyautogui.scroll, clicks)


# Import os for environment variables
import os
