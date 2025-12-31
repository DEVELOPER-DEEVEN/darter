# Windows Computer Use Agent - Desktop Client

The Windows Agent is a standalone application that runs on the user's Windows PC and executes commands received from the WCUA backend.

## Features

- 🔄 **Continuous Polling**: Polls backend every 5 seconds for pending commands
- ⚡ **Automatic Execution**: Executes commands using PyAutoGUI and keyboard control
- 📊 **Real-time Reporting**: Reports execution results back to backend
- 🔒 **Secure**: Uses API key authentication
- 🖥️ **System Tray Integration**: Runs minimized in system tray
- 🚀 **Auto-start**: Runs automatically on Windows startup
- 📝 **Comprehensive Logging**: Detailed logs for debugging
- 🔄 **Auto-update**: Checks for updates on startup

## Installation

### Quick Install

1. Download the latest `wcua-agent-installer.exe` from releases
2. Run the installer
3. Enter your API key when prompted
4. The agent will start automatically

### Manual Installation

```bash
# Clone the repository
cd windows-agent

# Install dependencies
pip install -r requirements.txt

# Configure
copy config.example.json config.json
# Edit config.json with your API key and backend URL

# Run
python agent.py
```

## Configuration

Edit `config.json`:

```json
{
  "backend_url": "https://your-backend.com",
  "api_key": "wcua_your_api_key_here",
  "poll_interval": 5,
  "auto_start": true,
  "log_level": "INFO"
}
```

## Usage

### Running as Foreground Application

```bash
python agent.py
```

### Installing as Windows Service

```bash
python installer.py install
python installer.py start
```

### System Tray

- **Green icon**: Connected and ready
- **Yellow icon**: Executing command
- **Red icon**: Connection error
- **Right-click** for menu: Status, Settings, Quit

## Troubleshooting

### Agent not connecting

1. Check `config.json` has correct backend URL
2. Verify API key is valid
3. Check firewall settings
4. Review logs in `logs/agent.log`

### Commands not executing

1. Check Windows UAC settings
2. Ensure agent has necessary permissions
3. Review execution logs

### Performance issues

1. Increase `poll_interval` in config
2. Close unnecessary applications
3. Check CPU/memory usage

## Development

```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Run tests
pytest tests/

# Build executable
python build.py
```

## Security

- API keys are stored encrypted
- All communication over HTTPS
- No data stored locally except logs
- Logs rotated and cleaned automatically

## License

Copyright © 2025 WCUA Team
