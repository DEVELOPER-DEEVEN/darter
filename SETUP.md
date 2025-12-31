# WCUA Backend - Setup Guide

## Prerequisites Installation

### Windows

1. **Python 3.11+**
   ```powershell
   # Download from python.org or use winget
   winget install Python.Python.3.11
   ```

2. **PostgreSQL 15+**
   ```powershell
   winget install PostgreSQL.PostgreSQL
   ```

3. **Redis**
   ```powershell
   # Download from https://github.com/microsoftarchive/redis/releases
   # Or use Docker
   docker run -d -p 6379:6379 redis:7-alpine
   ```

4. **Docker Desktop**
   ```powershell
   winget install Docker.DockerDesktop
   ```

### Linux (Ubuntu/Debian)

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Python 3.11
sudo apt install python3.11 python3.11-venv python3-pip -y

# PostgreSQL
sudo apt install postgresql postgresql-contrib -y
sudo systemctl start postgresql
sudo systemctl enable postgresql

# Redis
sudo apt install redis-server -y
sudo systemctl start redis
sudo systemctl enable redis

# Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
```

### macOS

```bash
# Install Homebrew if not installed
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Python
brew install python@3.11

# PostgreSQL
brew install postgresql@15
brew services start postgresql@15

# Redis
brew install redis
brew services start redis

# Docker
brew install --cask docker
```

## Database Setup

### Create Database

```bash
# Connect to PostgreSQL
sudo -u postgres psql

# Create user and database
CREATE USER wcua_user WITH PASSWORD 'wcua_password_2024';
CREATE DATABASE wcua_db OWNER wcua_user;
GRANT ALL PRIVILEGES ON DATABASE wcua_db TO wcua_user;
\q
```

### Run Migrations

```bash
cd backend
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Initialize Alembic (if not already done)
alembic init alembic

# Create migration
alembic revision --autogenerate -m "Initial schema"

# Apply migrations
alembic upgrade head
```

## Configuration

### Environment Variables

1. Copy `.env.example` to `.env`:
   ```bash
   cp backend/.env.example backend/.env
   ```

2. Edit `backend/.env`:
   ```env
   # Database
   DATABASE_URL=postgresql://wcua_user:wcua_password_2024@localhost:5432/wcua_db
   
   # Azure OpenAI (if using cloud)
   AZURE_OPENAI_API_KEY=<your-key>
   AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com/
   
   # Security
   JWT_SECRET_KEY=<generate-random-32-char-string>
   APP_SECRET_KEY=<generate-random-32-char-string>
   ```

3. Generate secure keys:
   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

## Running the Application

### Development Mode

```bash
cd backend
source venv/bin/activate

# Start API server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Production Mode

```bash
# Using Gunicorn
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# Using Docker
docker-compose up -d
```

## Testing

```bash
# Install test dependencies (if not already installed)
pip install pytest pytest-asyncio pytest-cov

# Run tests
pytest

# With coverage
pytest --cov=app --cov-report=html
open htmlcov/index.html  # View coverage report
```

## Troubleshooting

### Port Already in Use

```bash
# Find process using port 8000
lsof -i :8000  # Linux/macOS
netstat -ano | findstr :8000  # Windows

# Kill process
kill -9 <PID>  # Linux/macOS
taskkill /PID <PID> /F  # Windows
```

### Database Connection Error

```bash
# Check PostgreSQL is running
sudo systemctl status postgresql  # Linux
brew services list | grep postgresql  # macOS
Get-Service postgresql*  # Windows PowerShell

# Test connection
psql -U wcua_user -d wcua_db -h localhost
```

### Module Not Found

```bash
# Ensure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

## Next Steps

1. ✅ Install prerequisites
2. ✅ Create database
3. ✅ Configure environment
4. ✅ Run migrations
5. ✅ Start server
6. ✅ Run tests
7. 📱 Set up mobile app (see mobile-app/README.md)
8. 🌐 Set up web dashboard (see web-dashboard/README.md)
