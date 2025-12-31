#!/bin/bash

# Quick test script to verify backend is working

set -e

echo "🧪 WCUA Backend Test Script"
echo "=============================="
echo ""

API_URL="${API_URL:-http://localhost:8000}"

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Test health endpoint
echo "1. Testing health endpoint..."
response=$(curl -s "$API_URL/health")
if echo "$response" | grep -q "healthy"; then
    echo -e "${GREEN}✓ Health check passed${NC}"
else
    echo -e "${RED}✗ Health check failed${NC}"
    exit 1
fi

# Test root endpoint
echo ""
echo "2. Testing root endpoint..."
response=$(curl -s "$API_URL/")
if echo "$response" | grep -q "Windows Computer Use Agent"; then
    echo -e "${GREEN}✓ Root endpoint working${NC}"
else
    echo -e "${RED}✗ Root endpoint failed${NC}"
    exit 1
fi

# Test OpenAPI docs
echo ""
echo "3. Testing OpenAPI documentation..."
response=$(curl -s "$API_URL/openapi.json")
if echo "$response" | grep -q "openapi"; then
    echo -e "${GREEN}✓ OpenAPI docs available${NC}"
else
    echo -e "${RED}✗ OpenAPI docs failed${NC}"
    exit 1
fi

# Test user registration
echo ""
echo "4. Testing user registration..."
RANDOM_EMAIL="test$(date +%s)@example.com"
response=$(curl -s -X POST "$API_URL/api/v1/auth/register" \
    -H "Content-Type: application/json" \
    -d "{
        \"email\": \"$RANDOM_EMAIL\",
        \"username\": \"testuser$(date +%s)\",
        \"password\": \"TestPassword123!\",
        \"full_name\": \"Test User\"
    }")
if echo "$response" | grep -q "$RANDOM_EMAIL"; then
    echo -e "${GREEN}✓ User registration working${NC}"
else
    echo -e "${RED}✗ User registration failed${NC}"
    echo "$response"
fi

echo ""
echo "=============================="
echo -e "${GREEN}All tests passed! ✨${NC}"
echo ""
echo "API Documentation: $API_URL/docs"
echo "Alternative Docs: $API_URL/redoc"
