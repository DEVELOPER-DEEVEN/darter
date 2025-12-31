# WCUA - Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Step 1: Prerequisites

Make sure you have installed:
- Python 3.11+
- Docker Desktop
- Git

### Step 2: Clone & Setup

```bash
# Clone repository
git clone https://github.com/DEVELOPER-DEEVEN/darter.git
cd darter

# Make scripts executable
chmod +x scripts/*.sh

# Run automated setup
./scripts/setup_dev.sh
```

### Step 3: Configure

Edit `backend/.env` with your keys:
```env
# Minimum required configuration
DATABASE_URL=postgresql://wcua_user:wcua_password_2024@localhost:5432/wcua_db
JWT_SECRET_KEY=<generate-random-32-chars>

# Optional: For cloud LLM
AZURE_OPENAI_API_KEY=<your-key>
AZURE_OPENAI_ENDPOINT=<your-endpoint>
```

Generate secret keys:
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

### Step 4: Start Services

```bash
# Start database and Redis
docker-compose up -d postgres redis

# Start API server
./scripts/dev.sh
```

### Step 5: Test

```bash
# In a new terminal
./scripts/test_api.sh
```

## 📖 Access Documentation

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

## 🎯 Quick API Test

### 1. Register User
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "username": "testuser",
    "password": "TestPassword123!",
    "full_name": "Test User"
  }'
```

### 2. Login
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "TestPassword123!"
  }'
```

Copy the `access_token` from response.

### 3. Execute Command
```bash
TOKEN="<your-access-token>"

curl -X POST http://localhost:8000/api/v1/commands/execute \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "command_text": "Open Notepad and type Hello World",
    "source": "api"
  }'
```

### 4. Check Status
```bash
COMMAND_ID="<command-id-from-previous-response>"

curl http://localhost:8000/api/v1/commands/$COMMAND_ID \
  -H "Authorization: Bearer $TOKEN"
```

## 🐛 Troubleshooting

### Port 8000 already in use
```bash
# Find and kill process
lsof -i :8000
kill -9 <PID>
```

### Database connection error
```bash
# Restart PostgreSQL
docker-compose restart postgres

# Check if running
docker-compose ps
```

### Module not found
```bash
# Reinstall dependencies
source backend/venv/bin/activate
pip install -r backend/requirements.txt
```

## 📚 Next Steps

1. ✅ Read [SETUP.md](SETUP.md) for detailed setup
2. ✅ Check [DEVELOPER GUIDE.md](DEVELOPER%20GUIDE.md) for implementation details
3. ✅ See [BACKEND_COMPLETION.md](BACKEND_COMPLETION.md) for feature list
4. ✅ Review API at http://localhost:8000/docs

## 🎉 You're Ready!

The backend is fully functional. You can now:
- Build frontend applications
- Integrate with mobile apps
- Deploy to production
- Extend functionality

---

**Need help?** Check the documentation or open an issue.
