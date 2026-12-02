param(
    [Parameter(Mandatory=$true)][string]$ProjectId,
    [string]$Region = "us-central1",
    [string]$InstanceName = "travel-analytics-pg",
    [string]$DbName = "travel_analytics",
    [string]$DbUser = "travel_admin",
    [Parameter(Mandatory=$true)][string]$DbPassword,
    [string]$JwtSecret = "corporate_travel_analytics_secure_jwt_secret_key_production_2026_enterprise"
)

Write-Host "1. Setting GCP Project to $ProjectId..." -ForegroundColor Cyan
gcloud config set project $ProjectId
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "2. Enabling Cloud Run, Cloud Build, Artifact Registry, and Cloud SQL Admin APIs..." -ForegroundColor Cyan
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com sqladmin.googleapis.com
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Could not enable GCP APIs. Ensure Billing is linked/enabled on project '$ProjectId'." -ForegroundColor Red
    exit 1
}

Write-Host "3. Ensuring Cloud SQL PostgreSQL 16 instance '$InstanceName' exists..." -ForegroundColor Cyan
$existingSql = gcloud sql instances list --filter="name=$InstanceName" --format="value(name)" 2>$null
if (-not $existingSql) {
    gcloud sql instances create $InstanceName --database-version=POSTGRES_16 --edition=ENTERPRISE --tier=db-f1-micro --region=$Region
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    gcloud sql databases create $DbName --instance=$InstanceName
    gcloud sql users create $DbUser --instance=$InstanceName --password=$DbPassword
}

$ConnectionName = gcloud sql instances describe $InstanceName --format="value(connectionName)"
$DatabaseUrl = "postgresql://${DbUser}:${DbPassword}@/${DbName}?host=/cloudsql/${ConnectionName}"

Write-Host "4. Building & Deploying to Cloud Run (min-instances=1, concurrency=80, Cloud SQL PostgreSQL)..." -ForegroundColor Cyan
gcloud builds submit --tag "gcr.io/$ProjectId/corporate-travel-analytics:latest"
gcloud run deploy corporate-travel-analytics `
    --image "gcr.io/$ProjectId/corporate-travel-analytics:latest" `
    --region $Region `
    --platform managed `
    --allow-unauthenticated `
    --port 8000 `
    --cpu 1 `
    --memory 1Gi `
    --min-instances 1 `
    --max-instances 5 `
    --concurrency 80 `
    --timeout 300 `
    --add-cloudsql-instances $ConnectionName `
    --set-env-vars "ENV=production,ENVIRONMENT=production,ACCESS_TOKEN_EXPIRE_HOURS=72,JWT_SECRET_KEY=$JwtSecret,DATABASE_URL=$DatabaseUrl"

Write-Host "DEPLOYMENT COMPLETE! Service URL:" -ForegroundColor Green
gcloud run services describe corporate-travel-analytics --region $Region --format="value(status.url)"
