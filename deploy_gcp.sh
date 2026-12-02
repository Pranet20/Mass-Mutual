#!/usr/bin/env bash
set -euo pipefail

PROJECT_ID="${1:-$(gcloud config get-value project 2>/dev/null)}"
REGION="${REGION:-us-central1}"
INSTANCE_NAME="${INSTANCE_NAME:-travel-analytics-pg}"
DB_NAME="${DB_NAME:-travel_analytics}"
DB_USER="${DB_USER:-travel_admin}"
DB_PASS="${DB_PASS:-TravelAnalytics2026!}"
JWT_SECRET="${JWT_SECRET:-corporate_travel_analytics_secure_jwt_secret_key_production_2026_enterprise}"

if [[ -z "$PROJECT_ID" ]]; then
  echo "Usage: bash deploy_gcp.sh <PROJECT_ID>"
  exit 1
fi

echo "1. Setting GCP Project to $PROJECT_ID..."
gcloud config set project "$PROJECT_ID"

echo "2. Enabling Cloud Run, Cloud Build, Artifact Registry, and Cloud SQL Admin APIs..."
gcloud services enable \
  run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  sqladmin.googleapis.com

echo "3. Ensuring Cloud SQL PostgreSQL 16 (Enterprise edition, db-f1-micro) instance '$INSTANCE_NAME' exists..."
if ! gcloud sql instances describe "$INSTANCE_NAME" >/dev/null 2>&1; then
  gcloud sql instances create "$INSTANCE_NAME" \
    --database-version=POSTGRES_16 \
    --edition=ENTERPRISE \
    --tier=db-f1-micro \
    --region="$REGION"
fi

if ! gcloud sql databases describe "$DB_NAME" --instance="$INSTANCE_NAME" >/dev/null 2>&1; then
  gcloud sql databases create "$DB_NAME" --instance="$INSTANCE_NAME"
fi

if ! gcloud sql users list --instance="$INSTANCE_NAME" --format="value(name)" | grep -qx "$DB_USER"; then
  gcloud sql users create "$DB_USER" --instance="$INSTANCE_NAME" --password="$DB_PASS"
else
  gcloud sql users set-password "$DB_USER" --instance="$INSTANCE_NAME" --password="$DB_PASS"
fi

CONN_NAME="$(gcloud sql instances describe "$INSTANCE_NAME" --format='value(connectionName)')"
DATABASE_URL="postgresql://${DB_USER}:${DB_PASS}@/${DB_NAME}?host=/cloudsql/${CONN_NAME}"

echo "4. Building container image via Cloud Build..."
gcloud builds submit --tag "gcr.io/${PROJECT_ID}/corporate-travel-analytics:latest"

echo "5. Deploying to Cloud Run (min-instances=1, concurrency=80, Cloud SQL PostgreSQL)..."
gcloud run deploy corporate-travel-analytics \
  --image "gcr.io/${PROJECT_ID}/corporate-travel-analytics:latest" \
  --region "$REGION" \
  --platform managed \
  --allow-unauthenticated \
  --port 8000 \
  --cpu 1 \
  --memory 1Gi \
  --min-instances 1 \
  --max-instances 5 \
  --concurrency 80 \
  --timeout 300 \
  --add-cloudsql-instances "$CONN_NAME" \
  --set-env-vars "ENV=production,ENVIRONMENT=production,ACCESS_TOKEN_EXPIRE_HOURS=72,JWT_SECRET_KEY=${JWT_SECRET},DATABASE_URL=${DATABASE_URL}"

echo "DEPLOYMENT COMPLETE! Service URL:"
gcloud run services describe corporate-travel-analytics --region "$REGION" --format="value(status.url)"
