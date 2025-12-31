"""
Windows Computer Use Agent - Main Application
Polls backend for commands and executes them locally
"""
import asyncio
import logging
import sys
import signal
import json
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime
import httpx

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from backend.app.services.action_executor import ActionExecutor
from config import Config
from logger_setup import setup_logging

logger = logging.getLogger(__name__)


class WindowsAgent:
    """Main Windows Agent class"""
    
    def __init__(self, config: Config):
        self.config = config
        self.executor = ActionExecutor()
        self.running = False
        self.current_command = None
        self.client = httpx.AsyncClient(
            base_url=config.backend_url,
            headers={
                "X-API-Key": config.api_key,
                "User-Agent": f"WCUA-Windows-Agent/{config.version}"
            },
            timeout=30.0
        )
        
    async def start(self):
        """Start the agent"""
        logger.info("Starting Windows Computer Use Agent...")
        logger.info(f"Backend URL: {self.config.backend_url}")
        logger.info(f"Poll interval: {self.config.poll_interval} seconds")
        
        # Test connection
        if not await self.test_connection():
            logger.error("Failed to connect to backend. Please check configuration.")
            return False
        
        logger.info("✓ Successfully connected to backend")
        self.running = True
        
        # Start polling loop
        await self.poll_loop()
        
        return True
    
    async def stop(self):
        """Stop the agent gracefully"""
        logger.info("Stopping Windows Computer Use Agent...")
        self.running = False
        await self.client.aclose()
        logger.info("Agent stopped")
    
    async def test_connection(self) -> bool:
        """Test connection to backend"""
        try:
            response = await self.client.get("/health")
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False
    
    async def poll_loop(self):
        """Main polling loop"""
        consecutive_errors = 0
        max_consecutive_errors = 5
        
        while self.running:
            try:
                # Fetch pending commands
                commands = await self.fetch_pending_commands()
                
                if commands:
                    logger.info(f"Found {len(commands)} pending command(s)")
                    
                    for command in commands:
                        if not self.running:
                            break
                        
                        await self.execute_command(command)
                
                # Reset error counter on success
                consecutive_errors = 0
                
            except Exception as e:
                consecutive_errors += 1
                logger.error(f"Error in poll loop: {e}")
                
                if consecutive_errors >= max_consecutive_errors:
                    logger.critical(f"Too many consecutive errors ({consecutive_errors}). Stopping agent.")
                    self.running = False
                    break
            
            # Wait before next poll
            await asyncio.sleep(self.config.poll_interval)
    
    async def fetch_pending_commands(self) -> list:
        """Fetch pending commands from backend"""
        try:
            response = await self.client.get("/api/v1/commands/pending")
            
            if response.status_code == 200:
                data = response.json()
                return data.get("commands", [])
            elif response.status_code == 401:
                logger.error("Authentication failed. Please check your API key.")
                self.running = False
                return []
            else:
                logger.warning(f"Unexpected response: {response.status_code}")
                return []
                
        except httpx.TimeoutException:
            logger.warning("Request timeout while fetching commands")
            return []
        except Exception as e:
            logger.error(f"Error fetching commands: {e}")
            return []
    
    async def execute_command(self, command: Dict[str, Any]):
        """Execute a single command"""
        command_id = command.get("id")
        command_text = command.get("command_text")
        actions = command.get("actions", [])
        
        logger.info(f"Executing command {command_id}: {command_text}")
        self.current_command = command_id
        
        try:
            # Update status to executing
            await self.update_command_status(command_id, "executing")
            
            # Execute actions
            if not actions:
                logger.warning(f"No actions found for command {command_id}")
                await self.report_error(command_id, "No actions to execute")
                return
            
            result = await self.executor.execute_actions(actions)
            
            # Report result
            if result.get("success"):
                logger.info(f"Command {command_id} completed successfully")
                await self.report_success(command_id, result)
            else:
                logger.error(f"Command {command_id} failed: {result.get('error')}")
                await self.report_error(command_id, result.get("error"))
                
        except Exception as e:
            logger.exception(f"Exception executing command {command_id}")
            await self.report_error(command_id, str(e))
        
        finally:
            self.current_command = None
    
    async def update_command_status(self, command_id: str, status: str):
        """Update command status"""
        try:
            await self.client.patch(
                f"/api/v1/commands/{command_id}/status",
                json={"status": status}
            )
        except Exception as e:
            logger.error(f"Error updating status: {e}")
    
    async def report_success(self, command_id: str, result: Dict[str, Any]):
        """Report successful execution"""
        try:
            payload = {
                "status": "completed",
                "result": {
                    "success": True,
                    "completed_actions": result.get("completed_actions"),
                    "total_actions": result.get("total_actions"),
                    "execution_log": result.get("execution_log"),
                    "completed_at": datetime.utcnow().isoformat()
                }
            }
            
            # Upload screenshots if any
            if result.get("screenshots"):
                payload["screenshots"] = await self.upload_screenshots(
                    command_id,
                    result["screenshots"]
                )
            
            response = await self.client.post(
                f"/api/v1/commands/{command_id}/result",
                json=payload
            )
            
            if response.status_code != 200:
                logger.warning(f"Failed to report success: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Error reporting success: {e}")
    
    async def report_error(self, command_id: str, error_message: str):
        """Report execution error"""
        try:
            payload = {
                "status": "failed",
                "error_message": error_message,
                "failed_at": datetime.utcnow().isoformat()
            }
            
            response = await self.client.post(
                f"/api/v1/commands/{command_id}/result",
                json=payload
            )
            
            if response.status_code != 200:
                logger.warning(f"Failed to report error: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Error reporting error: {e}")
    
    async def upload_screenshots(self, command_id: str, screenshots: list) -> list:
        """Upload screenshots and return URLs"""
        uploaded_urls = []
        
        for idx, screenshot_base64 in enumerate(screenshots):
            try:
                response = await self.client.post(
                    f"/api/v1/commands/{command_id}/screenshots",
                    json={
                        "index": idx,
                        "data": screenshot_base64
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    uploaded_urls.append(data.get("url"))
                    
            except Exception as e:
                logger.error(f"Error uploading screenshot {idx}: {e}")
        
        return uploaded_urls


async def main():
    """Main entry point"""
    # Load configuration
    config = Config.load()
    
    # Setup logging
    setup_logging(config.log_level, config.log_file)
    
    # Create agent
    agent = WindowsAgent(config)
    
    # Setup signal handlers for graceful shutdown
    def signal_handler(sig, frame):
        logger.info("Received shutdown signal")
        asyncio.create_task(agent.stop())
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Start agent
    try:
        await agent.start()
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    finally:
        await agent.stop()


if __name__ == "__main__":
    # Check Python version
    if sys.version_info < (3, 9):
        print("ERROR: Python 3.9 or higher is required")
        sys.exit(1)
    
    # Run agent
    try:
        asyncio.run(main())
    except Exception as e:
        logger.exception("Fatal error")
        sys.exit(1)
