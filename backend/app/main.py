"""
WCUA Backend API - Main Application
Windows Computer Use Agent Premium v2.0
"""
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError
from contextlib import asynccontextmanager
import logging
import os
from datetime import datetime

from app.database import create_tables, engine
from app.config.firebase_config import init_firebase
from app.middleware.error_handler import (
    APIError,
    api_error_handler,
    validation_error_handler,
    database_error_handler,
    general_exception_handler
)
from app.routes import auth, commands, users, agent

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan events for startup and shutdown"""
    # Startup
    logger.info("Starting WCUA API...")
    
    # Initialize Firebase Admin SDK
    try:
        init_firebase()
        logger.info("✅ Firebase Authentication initialized")
    except Exception as e:
        logger.error(f"❌ Firebase initialization failed: {e}")
        if os.getenv("APP_ENV") == "production":
            raise
        logger.warning("Continuing without Firebase (development mode)")
    
    # Validate critical configuration
    app_env = os.getenv("APP_ENV", "development")
    
    if app_env == "production":
        # Validate Firebase configuration in production
        firebase_project_id = os.getenv("FIREBASE_PROJECT_ID")
        firebase_private_key = os.getenv("FIREBASE_PRIVATE_KEY")
        firebase_service_account = os.getenv("FIREBASE_SERVICE_ACCOUNT_PATH")
        
        if not firebase_project_id and not firebase_service_account:
            logger.critical("Firebase configuration missing in production!")
            raise ValueError("FIREBASE_PROJECT_ID or FIREBASE_SERVICE_ACCOUNT_PATH required in production")
        
        if firebase_private_key and "YOUR_PRIVATE_KEY_HERE" in firebase_private_key:
            logger.critical("Default Firebase private key detected in production!")
            raise ValueError("Must set real Firebase credentials")
        
        app_secret = os.getenv("APP_SECRET_KEY")
        if not app_secret or len(app_secret) < 32:
            logger.critical("APP_SECRET_KEY must be set and at least 32 characters in production!")
            raise ValueError("APP_SECRET_KEY not properly configured for production")
    
    # Create database tables
    await create_tables()
    logger.info("Database tables created/verified")
    
    yield
    
    # Shutdown
    logger.info("Shutting down WCUA API...")
    engine.dispose()


# Create FastAPI application
app = FastAPI(
    title=os.getenv("APP_TITLE", "Windows Computer Use Agent API"),
    description=os.getenv("APP_DESCRIPTION", "AI-powered Windows automation agent with natural language control"),
    version=os.getenv("APP_VERSION", "2.0.0"),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# CORS Configuration
allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:3001").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"]
)

# Exception handlers
app.add_exception_handler(APIError, api_error_handler)
app.add_exception_handler(RequestValidationError, validation_error_handler)
app.add_exception_handler(SQLAlchemyError, database_error_handler)
app.add_exception_handler(Exception, general_exception_handler)

# Include routers
app.include_router(auth.router)
app.include_router(commands.router)
app.include_router(users.router)
app.include_router(agent.router)


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": os.getenv("APP_VERSION", "2.0.0"),
        "environment": os.getenv("APP_ENV", "development")
    }


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """
    Root endpoint with API information
    """
    return {
        "name": "Windows Computer Use Agent API",
        "version": "2.0.0",
        "description": "AI-powered Windows automation agent with natural language control",
        "documentation": "/docs",
        "health": "/health",
        "endpoints": {
            "auth": "/api/v1/auth",
            "commands": "/api/v1/commands",
            "users": "/api/v1/users"
        }
    }


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests"""
    start_time = datetime.utcnow()
    
    # Process request
    response = await call_next(request)
    
    # Calculate duration
    duration = (datetime.utcnow() - start_time).total_seconds()
    
    # Log request
    logger.info(
        f"{request.method} {request.url.path} - {response.status_code} - {duration:.3f}s",
        extra={
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration": duration
        }
    )
    
    return response


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        reload=os.getenv("RELOAD", "True") == "True",
        log_level=os.getenv("LOG_LEVEL", "info").lower()
    )
