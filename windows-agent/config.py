"""
Configuration management for Windows Agent
"""
import json
import os
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, asdict


@dataclass
class Config:
    """Agent configuration"""
    backend_url: str = "http://localhost:8000"
    api_key: str = ""
    poll_interval: int = 5
    log_level: str = "INFO"
    log_file: str = "logs/agent.log"
    auto_start: bool = False
    version: str = "2.0.0"
    max_retries: int = 3
    retry_delay: int = 2
    
    @classmethod
    def load(cls, config_file: str = "config.json") -> "Config":
        """Load configuration from file"""
        config_path = Path(__file__).parent / config_file
        
        if config_path.exists():
            with open(config_path, 'r') as f:
                data = json.load(f)
                return cls(**data)
        else:
            # Create default config
            config = cls()
            config.save(config_file)
            return config
    
    def save(self, config_file: str = "config.json"):
        """Save configuration to file"""
        config_path = Path(__file__).parent / config_file
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(config_path, 'w') as f:
            json.dump(asdict(self), f, indent=2)
    
    def validate(self) -> tuple[bool, Optional[str]]:
        """Validate configuration"""
        if not self.backend_url:
            return False, "Backend URL is required"
        
        if not self.api_key:
            return False, "API key is required"
        
        if not self.api_key.startswith("wcua_"):
            return False, "Invalid API key format (must start with 'wcua_')"
        
        if self.poll_interval < 1:
            return False, "Poll interval must be at least 1 second"
        
        if self.poll_interval > 60:
            return False, "Poll interval too long (max 60 seconds recommended)"
        
        return True, None
