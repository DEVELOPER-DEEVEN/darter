# 🎯 WCUA Quick Start Guide

## For Developers Getting Started

### 1. Firebase Setup (REQUIRED - 10 minutes)

WCUA now uses **Firebase Authentication** for enterprise-grade security.

**Quick Setup:**

1. **Create Firebase Project**
   - Go to https://console.firebase.google.com/
   - Click "Add project" → Enter name → Create

2. **Enable Authentication**
   - Click "Authentication" → "Get started"
   - Enable "Email/Password" sign-in method
   - (Optional) Enable Google, Phone, etc.

3. **Get Credentials**
   - Go to Project Settings (gear icon) → Service Accounts
   - Click "Generate new private key"
   - Save as `firebase-service-account.json` in project root
   - **Add to .gitignore** (NEVER commit this file!)

4. **Update .env**
   ```bash
   FIREBASE_SERVICE_ACCOUNT_PATH=./firebase-service-account.json
   ```

📚 **Full guide:** [FIREBASE_SETUP.md](FIREBASE_SETUP.md)

---

### 2. Backend Setup (5 minutes)

```bash
# Navigate to backend
cd /workspaces/darter/backend

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env with your secrets

# Run database migrations
alembic upgrade head

# Start backend
uvicorn app.main:app --reload
```

**Backend will be available at:** http://localhost:8000  
**API Documentation:** http://localhost:8000/docs

### 2. Windows Agent Setup (3 minutes)

```bash
# Navigate to agent
cd /workspaces/darter/windows-agent

# Install dependencies
pip install -r requirements.txt

# Configure
cp config.example.json config.json
# Edit config.json:
# - backend_url: http://localhost:8000
# - api_key: (get from backend /docs - create user, then API key)

# Run agent
python agent.py
```

### 3. Create Test User & API Key

**Authentication has changed to Firebase!**

#### Option A: Via Firebase Console (easiest)
1. Open https://console.firebase.google.com/
2. Select your project → Authentication → Users
3. Click "Add user"
4. Enter email & password
5. User will be auto-created in backend on first login

#### Option B: Via Client SDK (recommended)
```javascript
// Web example
import { createUserWithEmailAndPassword } from "firebase/auth";
import { auth } from "./firebase";

const userCredential = await createUserWithEmailAndPassword(
  auth, 
  "test@example.com", 
  "Test123!@#"
);
const idToken = await userCredential.user.getIdToken();

// Send token to backend
const response = await fetch('http://localhost:8000/api/v1/auth/authenticate', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ id_token: idToken })
});
```

#### Create API Key for Windows Agent
1. Get Firebase ID token from client
2. Call API to create key:
   ```bash
   curl -X POST http://localhost:8000/api/v1/auth/api-keys \
     -H "Authorization: Bearer YOUR_FIREBASE_ID_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"name": "Windows Agent Key"}'
   ```
3. Copy the returned API key to `windows-agent/config.json`

### 4. Test Command Execution

1. Use `POST /api/v1/commands/execute` with the access token:
   ```json
   {
     "command_text": "Open Notepad and type Hello World",
     "source": "api",
     "include_screenshot": true
   }
   ```
2. Windows agent will poll, fetch the command, and execute it
3. Check results with `GET /api/v1/commands/{id}`

---

## Architecture Overview

```
Mobile App (TODO) ──┐
Web Dashboard (TODO)├──> FastAPI Backend ──> PostgreSQL
IVR System (TODO) ──┘         ↑                    
                              │ polls every 5s
                              │
                    Windows Agent (DONE)
                         ↓ executes
                    User's Windows PC
```

---

## File Structure

```
darter/
├── backend/                     # ✅ FastAPI Backend (95% complete)
│   ├── app/
│   │   ├── main.py             # ✅ App entry point
│   │   ├── database.py         # ✅ DB configuration
│   │   ├── models/             # ✅ 5 models (User, Command, APIKey, Session, CommandLog)
│   │   ├── routes/             # ✅ 4 route modules (auth, commands, users, agent)
│   │   ├── services/           # ✅ 4 services (Auth, Command, LLM, ActionExecutor)
│   │   ├── middleware/         # ✅ 2 middleware (auth, error_handler)
│   │   └── utils/              # ✅ Security utilities
│   ├── alembic/                # ✅ Database migrations
│   ├── tests/                  # ✅ Test suite (30+ tests)
│   └── requirements.txt        # ✅ All dependencies
│
├── windows-agent/              # ✅ Windows Agent (100% complete)
│   ├── agent.py                # ✅ Main polling application
│   ├── config.py               # ✅ Configuration management
│   ├── logger_setup.py         # ✅ Logging setup
│   └── requirements.txt        # ✅ Agent dependencies
│
├── docker-compose.yml          # ✅ PostgreSQL + Redis + API
├── .env                        # ✅ Environment variables
└── scripts/                    # ✅ Helper scripts
    ├── setup_dev.sh
    ├── dev.sh
    ├── test_api.sh
    └── deploy_azure.sh
```

---

## API Endpoints Quick Reference

### Authentication (Firebase)
- `POST /api/v1/auth/authenticate` - Authenticate with Firebase ID token
- `POST /api/v1/auth/logout` - Logout (revoke all sessions)
- `GET /api/v1/auth/me` - Get current user
- `POST /api/v1/auth/api-keys` - Create API key
- `GET /api/v1/auth/api-keys` - List API keys

**Authentication Header:**
```
Authorization: Bearer <firebase_id_token>
```

### Commands
- `POST /api/v1/commands/execute` - Execute command
- `GET /api/v1/commands/{id}` - Get command details
- `GET /api/v1/commands` - List user's commands
- `POST /api/v1/commands/{id}/cancel` - Cancel command

### Agent (for Windows Agent)
- `GET /api/v1/agent/commands/pending` - Fetch pending commands
- `PATCH /api/v1/agent/commands/{id}/status` - Update status
- `POST /api/v1/agent/commands/{id}/result` - Report result
- `POST /api/v1/agent/commands/{id}/screenshots` - Upload screenshot

### Users
- `GET /api/v1/users/me` - Get current user
- `PATCH /api/v1/users/me` - Update profile
- `GET /api/v1/users/me/settings` - Get settings

---

## Environment Variables Reference

### Required
- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `APP_SECRET_KEY` - App secret key (32+ chars in production)

### Firebase Authentication (REQUIRED)
**Choose one method:**

**Method 1: Service account file (easiest for dev)**
- `FIREBASE_SERVICE_ACCOUNT_PATH` - Path to firebase-service-account.json

**Method 2: Individual env vars (better for production/Docker)**
- `FIREBASE_PROJECT_ID` - Firebase project ID
- `FIREBASE_PRIVATE_KEY` - Firebase private key
- `FIREBASE_PRIVATE_KEY_ID` - Private key ID
- `FIREBASE_CLIENT_EMAIL` - Service account email
- `FIREBASE_CLIENT_ID` - Client ID
- `FIREBASE_AUTH_URI` - Auth URI (optional, has default)
- `FIREBASE_TOKEN_URI` - Token URI (optional, has default)
- `FIREBASE_AUTH_PROVIDER_CERT_URL` - Auth provider cert URL (optional)
- `FIREBASE_CLIENT_CERT_URL` - Client cert URL

### Optional
- `AZURE_OPENAI_API_KEY` - Azure OpenAI key
- `AZURE_OPENAI_ENDPOINT` - Azure OpenAI endpoint
- `OLLAMA_BASE_URL` - Ollama server URL
- `DEFAULT_LLM_PROVIDER` - cloud or local
- `LOG_LEVEL` - INFO, DEBUG, WARNING, ERROR

---

## Common Commands

```bash
# Backend
cd backend
pytest                          # Run tests
alembic upgrade head            # Run migrations
alembic revision -m "message"   # Create migration
uvicorn app.main:app --reload   # Start dev server
black app/                      # Format code
flake8 app/                     # Lint code

# Docker
docker-compose up -d            # Start services
docker-compose logs -f api      # View logs
docker-compose down             # Stop services

# Windows Agent
cd windows-agent
python agent.py                 # Run agent
python agent.py --help          # Show help
```

---

## Troubleshooting

### Backend won't start
- Check DATABASE_URL is correct
- Ensure PostgreSQL is running: `docker-compose ps`
- Run migrations: `alembic upgrade head`

### Windows Agent can't connect
- Check `config.json` has correct backend_url
- Verify API key is valid (create new one if needed)
- Check backend is running: `curl http://localhost:8000/health`

### Commands not executing
- Check agent logs: `windows-agent/logs/agent.log`
- Verify command status: GET `/api/v1/commands/{id}`
- Ensure agent is running and polling

---

## Security Checklist

Before production deployment:

- ✅ Change all default secrets in `.env`
- ✅ Use strong passwords (8+ chars, mixed case, numbers, symbols)
- ✅ Enable MFA for admin accounts
- ⚠️ Set up SSL/TLS certificates
- ⚠️ Configure firewall rules
- ⚠️ Enable rate limiting
- ⚠️ Set up monitoring (Sentry)
- ⚠️ Regular backups configured

---

## Next Steps

1. **Teja**: Build mobile app (React Native)
2. **Teja**: Build web dashboard (React.js)
3. **Teja**: Implement IVR system (Twilio)
4. **Both**: Integration testing
5. **Both**: User acceptance testing
6. **Both**: Production deployment

---

**Quick Links:**
- API Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health Check: http://localhost:8000/health

**For detailed information, see:**
- [DEEPEN_WORK_COMPLETE.md](DEEPEN_WORK_COMPLETE.md) - What's been built
- [DEFECTS_REPORT.md](DEFECTS_REPORT.md) - Known issues
- [backend/README.md](backend/README.md) - Backend details
- [windows-agent/README.md](windows-agent/README.md) - Agent details
