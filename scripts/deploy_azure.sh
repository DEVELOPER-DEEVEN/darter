#!/bin/bash

# WCUA Backend Deployment Script for Azure
# This script deploys the WCUA backend to Azure Container Instances

set -e

echo "=== WCUA Azure Deployment Script ==="
echo ""

# Configuration
RESOURCE_GROUP="${AZURE_RESOURCE_GROUP:-wcua-rg}"
LOCATION="${AZURE_LOCATION:-eastus}"
CONTAINER_REGISTRY="${AZURE_CONTAINER_REGISTRY:-wcuaregistry}"
IMAGE_NAME="wcua-backend"
IMAGE_TAG="${IMAGE_TAG:-latest}"
CONTAINER_NAME="wcua-api"
DNS_NAME_LABEL="wcua-api-${RANDOM}"

# Database configuration
DB_HOST="${DB_HOST:-wcua-postgres.postgres.database.azure.com}"
DB_NAME="${DB_NAME:-wcua_db}"
DB_USER="${DB_USER:-wcuaadmin}"
DB_PASSWORD="${DB_PASSWORD}"

echo "Configuration:"
echo "  Resource Group: $RESOURCE_GROUP"
echo "  Location: $LOCATION"
echo "  Container Registry: $CONTAINER_REGISTRY"
echo "  Image: $IMAGE_NAME:$IMAGE_TAG"
echo ""

# Check if Azure CLI is installed
if ! command -v az &> /dev/null; then
    echo "Error: Azure CLI is not installed"
    exit 1
fi

# Login to Azure
echo "Logging in to Azure..."
az login

# Create resource group if it doesn't exist
echo "Creating resource group..."
az group create \
    --name $RESOURCE_GROUP \
    --location $LOCATION

# Create container registry if it doesn't exist
echo "Creating container registry..."
az acr create \
    --resource-group $RESOURCE_GROUP \
    --name $CONTAINER_REGISTRY \
    --sku Basic \
    --admin-enabled true

# Build and push Docker image
echo "Building Docker image..."
docker build -t $IMAGE_NAME:$IMAGE_TAG ../backend/

echo "Tagging image..."
docker tag $IMAGE_NAME:$IMAGE_TAG $CONTAINER_REGISTRY.azurecr.io/$IMAGE_NAME:$IMAGE_TAG

echo "Logging in to container registry..."
az acr login --name $CONTAINER_REGISTRY

echo "Pushing image to registry..."
docker push $CONTAINER_REGISTRY.azurecr.io/$IMAGE_NAME:$IMAGE_TAG

# Get registry credentials
REGISTRY_PASSWORD=$(az acr credential show \
    --name $CONTAINER_REGISTRY \
    --query "passwords[0].value" \
    --output tsv)

# Create container instance
echo "Creating container instance..."
az container create \
    --resource-group $RESOURCE_GROUP \
    --name $CONTAINER_NAME \
    --image $CONTAINER_REGISTRY.azurecr.io/$IMAGE_NAME:$IMAGE_TAG \
    --registry-username $CONTAINER_REGISTRY \
    --registry-password $REGISTRY_PASSWORD \
    --dns-name-label $DNS_NAME_LABEL \
    --ports 8000 \
    --cpu 2 \
    --memory 4 \
    --environment-variables \
        DATABASE_URL="postgresql://$DB_USER:$DB_PASSWORD@$DB_HOST/$DB_NAME" \
        APP_ENV=production \
        APP_DEBUG=False

# Get container URL
CONTAINER_URL=$(az container show \
    --resource-group $RESOURCE_GROUP \
    --name $CONTAINER_NAME \
    --query "ipAddress.fqdn" \
    --output tsv)

echo ""
echo "=== Deployment Complete ==="
echo "API URL: http://$CONTAINER_URL:8000"
echo "API Docs: http://$CONTAINER_URL:8000/docs"
echo ""
echo "To view logs:"
echo "  az container logs --resource-group $RESOURCE_GROUP --name $CONTAINER_NAME"
echo ""
echo "To delete deployment:"
echo "  az container delete --resource-group $RESOURCE_GROUP --name $CONTAINER_NAME --yes"
