# 🔥 Firebase Authentication Setup Guide

## Overview

WCUA now uses **Firebase Authentication** instead of JWT-based authentication. This provides:

✅ **Enterprise-grade security** - Battle-tested by millions of apps  
✅ **Built-in MFA** - SMS, TOTP, phone authentication  
✅ **Social login** - Google, Facebook, Apple, GitHub, etc.  
✅ **Email verification** - Automatic email verification flows  
✅ **Password reset** - Built-in password recovery  
✅ **Rate limiting** - Automatic abuse prevention  
✅ **Token management** - Automatic refresh and revocation  

---

## 🚀 Quick Start

### 1. Create Firebase Project

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Click **"Add project"** or select existing project
3. Enter project name (e.g., "WCUA Production")
4. Enable Google Analytics (optional)
5. Click **"Create project"**

### 2. Enable Authentication

1. In Firebase Console, click **"Authentication"** in left sidebar
2. Click **"Get started"**
3. Go to **"Sign-in method"** tab
4. Enable providers you want:
   - ✅ **Email/Password** (required for basic auth)
   - ✅ **Google** (recommended for social login)
   - ⚙️ **Phone** (for SMS verification)
   - ⚙️ **Facebook, Twitter, GitHub** (optional)

### 3. Get Service Account Credentials

**Option A: Download JSON file (easiest for development)**

1. Go to **Project Settings** (gear icon) → **Service accounts**
2. Click **"Generate new private key"**
3. Save the JSON file as `firebase-service-account.json`
4. Place it in your project root (DO NOT commit to git!)
5. Set environment variable:
   ```bash
   FIREBASE_SERVICE_ACCOUNT_PATH=./firebase-service-account.json
   ```

**Option B: Use individual environment variables (better for production)**

1. Open the downloaded JSON file
2. Copy each value to your `.env` file (see `.env` template below)

---

## 📝 Environment Configuration

### Backend `.env` File

```bash
# Firebase Configuration
# Get from: Firebase Console > Project Settings > Service Accounts > Generate New Private Key

# Option A: Path to service account JSON file (easier for dev)
FIREBASE_SERVICE_ACCOUNT_PATH=./firebase-service-account.json

# Option B: Individual environment variables (better for production/Docker)
FIREBASE_PROJECT_ID=your-project-id
FIREBASE_PRIVATE_KEY_ID=abc123def456...
FIREBASE_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFA...\n-----END PRIVATE KEY-----\n"
FIREBASE_CLIENT_EMAIL=firebase-adminsdk-xxxxx@your-project-id.iam.gserviceaccount.com
FIREBASE_CLIENT_ID=123456789012345678901
FIREBASE_AUTH_URI=https://accounts.google.com/o/oauth2/auth
FIREBASE_TOKEN_URI=https://oauth2.googleapis.com/token
FIREBASE_AUTH_PROVIDER_CERT_URL=https://www.googleapis.com/oauth2/v1/certs
FIREBASE_CLIENT_CERT_URL=https://www.googleapis.com/robot/v1/metadata/x509/firebase-adminsdk-xxxxx%40your-project-id.iam.gserviceaccount.com

# Other settings
APP_ENV=production  # or development
APP_SECRET_KEY=your-secret-key-here-min-32-chars
```

### Docker Compose Configuration

Update your `docker-compose.yml`:

```yaml
services:
  api:
    environment:
      # Firebase (use Docker secrets in production)
      - FIREBASE_PROJECT_ID=${FIREBASE_PROJECT_ID}
      - FIREBASE_PRIVATE_KEY=${FIREBASE_PRIVATE_KEY}
      - FIREBASE_CLIENT_EMAIL=${FIREBASE_CLIENT_EMAIL}
      # OR mount service account file
    volumes:
      - ./firebase-service-account.json:/app/firebase-service-account.json:ro
    environment:
      - FIREBASE_SERVICE_ACCOUNT_PATH=/app/firebase-service-account.json
```

---

## 💻 Client-Side Setup

### Web App (React/JavaScript)

#### 1. Install Firebase SDK

```bash
npm install firebase
# or
yarn add firebase
```

#### 2. Initialize Firebase

```javascript
// src/firebase.js
import { initializeApp } from "firebase/app";
import { getAuth } from "firebase/auth";

const firebaseConfig = {
  apiKey: "AIzaSyC...",  // Get from Firebase Console > Project Settings
  authDomain: "your-project.firebaseapp.com",
  projectId: "your-project-id",
  storageBucket: "your-project.appspot.com",
  messagingSenderId: "123456789",
  appId: "1:123456789:web:abc123"
};

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
```

#### 3. Authentication Flow

```javascript
// src/auth.js
import { 
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signInWithPopup,
  GoogleAuthProvider,
  signOut
} from "firebase/auth";
import { auth } from "./firebase";

// Register new user
export async function registerUser(email, password) {
  const userCredential = await createUserWithEmailAndPassword(auth, email, password);
  const idToken = await userCredential.user.getIdToken();
  
  // Send token to backend
  const response = await fetch('http://localhost:8000/api/v1/auth/authenticate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id_token: idToken })
  });
  
  return await response.json();
}

// Login with email/password
export async function loginUser(email, password) {
  const userCredential = await signInWithEmailAndPassword(auth, email, password);
  const idToken = await userCredential.user.getIdToken();
  
  // Send token to backend
  const response = await fetch('http://localhost:8000/api/v1/auth/authenticate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id_token: idToken })
  });
  
  return await response.json();
}

// Login with Google
export async function loginWithGoogle() {
  const provider = new GoogleAuthProvider();
  const userCredential = await signInWithPopup(auth, provider);
  const idToken = await userCredential.user.getIdToken();
  
  // Send token to backend
  const response = await fetch('http://localhost:8000/api/v1/auth/authenticate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id_token: idToken })
  });
  
  return await response.json();
}

// Logout
export async function logoutUser() {
  // Call backend first
  const idToken = await auth.currentUser.getIdToken();
  await fetch('http://localhost:8000/api/v1/auth/logout', {
    method: 'POST',
    headers: { 'Authorization': `Bearer ${idToken}` }
  });
  
  // Then sign out from Firebase
  await signOut(auth);
}

// Get current ID token for API calls
export async function getIdToken() {
  if (!auth.currentUser) return null;
  return await auth.currentUser.getIdToken();
}
```

#### 4. Make Authenticated API Calls

```javascript
// src/api.js
import { getIdToken } from "./auth";

export async function executeCommand(commandText) {
  const idToken = await getIdToken();
  
  const response = await fetch('http://localhost:8000/api/v1/commands/execute', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${idToken}`  // Firebase ID token
    },
    body: JSON.stringify({
      command_text: commandText,
      source: 'web',
      include_screenshot: true
    })
  });
  
  return await response.json();
}
```

---

### Mobile App (Flutter/Dart)

#### 1. Install Firebase packages

```yaml
# pubspec.yaml
dependencies:
  firebase_core: ^2.24.0
  firebase_auth: ^4.15.0
```

#### 2. Initialize Firebase

```dart
// lib/main.dart
import 'package:firebase_core/firebase_core.dart';
import 'firebase_options.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Firebase.initializeApp(
    options: DefaultFirebaseOptions.currentPlatform,
  );
  runApp(MyApp());
}
```

#### 3. Authentication Flow

```dart
// lib/services/auth_service.dart
import 'package:firebase_auth/firebase_auth.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';

class AuthService {
  final FirebaseAuth _auth = FirebaseAuth.instance;
  final String baseUrl = 'http://localhost:8000/api/v1';
  
  // Register
  Future<Map<String, dynamic>> register(String email, String password) async {
    final userCredential = await _auth.createUserWithEmailAndPassword(
      email: email,
      password: password,
    );
    
    final idToken = await userCredential.user?.getIdToken();
    
    final response = await http.post(
      Uri.parse('$baseUrl/auth/authenticate'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'id_token': idToken}),
    );
    
    return jsonDecode(response.body);
  }
  
  // Login
  Future<Map<String, dynamic>> login(String email, String password) async {
    final userCredential = await _auth.signInWithEmailAndPassword(
      email: email,
      password: password,
    );
    
    final idToken = await userCredential.user?.getIdToken();
    
    final response = await http.post(
      Uri.parse('$baseUrl/auth/authenticate'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'id_token': idToken}),
    );
    
    return jsonDecode(response.body);
  }
  
  // Logout
  Future<void> logout() async {
    final idToken = await _auth.currentUser?.getIdToken();
    
    if (idToken != null) {
      await http.post(
        Uri.parse('$baseUrl/auth/logout'),
        headers: {'Authorization': 'Bearer $idToken'},
      );
    }
    
    await _auth.signOut();
  }
  
  // Get ID token for API calls
  Future<String?> getIdToken() async {
    return await _auth.currentUser?.getIdToken();
  }
}
```

---

### Mobile App (React Native)

#### 1. Install packages

```bash
npm install @react-native-firebase/app @react-native-firebase/auth
```

#### 2. Initialize and use

```javascript
import auth from '@react-native-firebase/auth';

// Register
async function register(email, password) {
  const userCredential = await auth().createUserWithEmailAndPassword(email, password);
  const idToken = await userCredential.user.getIdToken();
  
  const response = await fetch('http://localhost:8000/api/v1/auth/authenticate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id_token: idToken })
  });
  
  return await response.json();
}

// Login
async function login(email, password) {
  const userCredential = await auth().signInWithEmailAndPassword(email, password);
  const idToken = await userCredential.user.getIdToken();
  
  const response = await fetch('http://localhost:8000/api/v1/auth/authenticate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id_token: idToken })
  });
  
  return await response.json();
}
```

---

## 🔐 Security Best Practices

### 1. Token Refresh

Firebase tokens expire after 1 hour. Refresh automatically:

```javascript
import { onAuthStateChanged } from "firebase/auth";

onAuthStateChanged(auth, async (user) => {
  if (user) {
    // Token is automatically refreshed by Firebase
    const newToken = await user.getIdToken();
    // Use newToken for API calls
  }
});
```

### 2. Secure API Keys

- ✅ **Frontend**: Firebase API keys are safe to expose (they only identify your project)
- ❌ **Backend**: NEVER expose service account private keys
- ✅ Use environment variables for all secrets
- ✅ Add `firebase-service-account.json` to `.gitignore`

### 3. Enable MFA

In Firebase Console → Authentication → Settings:
- Enable **Multi-factor authentication**
- Choose SMS, TOTP, or both
- Firebase handles everything automatically

---

## 📊 Database Migration

Run migration to update database schema:

```bash
cd backend
alembic upgrade head
```

This will:
1. Add `firebase_uid` column to users table
2. Make `username` optional (Firebase may not provide it)
3. Remove `mfa_enabled` and `mfa_secret` (Firebase handles MFA)
4. Keep `hashed_password` temporarily for gradual migration

---

## 🧪 Testing

### Test Authentication Flow

```bash
# 1. Start backend
cd backend
uvicorn app.main:app --reload

# 2. Register user in Firebase Console or via client SDK

# 3. Get ID token from client

# 4. Test backend authentication
curl -X POST http://localhost:8000/api/v1/auth/authenticate \
  -H "Content-Type: application/json" \
  -d '{"id_token": "YOUR_FIREBASE_ID_TOKEN_HERE"}'

# 5. Use returned user info to make authenticated requests
curl -X GET http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer YOUR_FIREBASE_ID_TOKEN"
```

---

## 🎯 API Endpoints

### Authentication

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/auth/authenticate` | POST | Authenticate with Firebase ID token |
| `/api/v1/auth/logout` | POST | Logout and revoke all sessions |
| `/api/v1/auth/me` | GET | Get current user info |
| `/api/v1/auth/api-keys` | POST | Create API key for programmatic access |
| `/api/v1/auth/api-keys` | GET | List user's API keys |
| `/api/v1/auth/api-keys/{id}` | DELETE | Revoke API key |

---

## 🚨 Troubleshooting

### "Firebase initialization failed"

- Check that `FIREBASE_PROJECT_ID` is set correctly
- Verify service account JSON file path
- Ensure private key format includes newlines (`\n`)

### "Invalid Firebase token"

- Token may be expired (refresh on client)
- Check clock sync (Firebase requires accurate time)
- Verify you're using ID token, not access token

### "User not found"

- User will be auto-created on first authentication
- Check database connectivity
- Verify `firebase_uid` column exists (run migration)

---

## 📚 Additional Resources

- [Firebase Auth Documentation](https://firebase.google.com/docs/auth)
- [Firebase Admin SDK](https://firebase.google.com/docs/admin/setup)
- [Firebase Security Rules](https://firebase.google.com/docs/rules)
- [WCUA API Documentation](http://localhost:8000/docs)

---

## ✅ Checklist

Before going to production:

- [ ] Firebase project created
- [ ] Email/Password authentication enabled
- [ ] Service account credentials configured
- [ ] Environment variables set in `.env`
- [ ] Firebase credentials added to deployment secrets
- [ ] Database migration executed
- [ ] Client SDK initialized
- [ ] Authentication flow tested
- [ ] Token refresh implemented
- [ ] Error handling added
- [ ] MFA enabled (optional but recommended)
- [ ] Rate limiting configured
- [ ] Monitoring/logging set up
