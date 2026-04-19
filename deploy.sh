#!/bin/bash
# Deploy Translator to Google Cloud Run
#
# Usage:
#   ./deploy.sh <cloudflare-tunnel-url>
#
# Example:
#   ./deploy.sh https://abc123.trycloudflare.com
#
# Prerequisites:
#   - gcloud CLI installed and authenticated (gcloud auth login)
#   - Cloud Run API enabled: https://console.cloud.google.com/apis/library/run.googleapis.com
#   - Cloudflare tunnel running locally: cloudflared tunnel --url http://localhost:11434
#
set -e

TUNNEL_URL="${1:?Usage: ./deploy.sh <cloudflare-tunnel-url>}"
PROJECT=$(gcloud config get-value project)
REGION=us-central1
SERVICE=translator
BUCKET="${PROJECT}-translator-data"
IMAGE="gcr.io/${PROJECT}/${SERVICE}"

echo "→ Project:  $PROJECT"
echo "→ Service:  $SERVICE"
echo "→ Tunnel:   $TUNNEL_URL"
echo ""

# Create GCS bucket for SQLite persistence (silently skip if already exists)
echo "→ Ensuring Cloud Storage bucket: gs://$BUCKET"
gsutil mb -l "$REGION" "gs://$BUCKET" 2>/dev/null || true

# Build and push container image via Cloud Build
echo "→ Building container..."
gcloud builds submit --tag "$IMAGE" ./translator

# Deploy to Cloud Run
echo "→ Deploying to Cloud Run..."
gcloud run deploy "$SERVICE" \
  --image "$IMAGE" \
  --region "$REGION" \
  --platform managed \
  --allow-unauthenticated \
  --memory 512Mi \
  --cpu 1 \
  --max-instances 1 \
  --concurrency 10 \
  --set-env-vars "OLLAMA_BASE_URL=${TUNNEL_URL},DATA_DIR=/data,DISPLAY_UI=false" \
  --add-volume "name=db,type=cloud-storage,bucket=${BUCKET}" \
  --add-volume-mount "volume=db,mount-path=/data"

URL=$(gcloud run services describe "$SERVICE" --region "$REGION" --format "value(status.url)")
echo ""
echo "✓ Deployed! Your Translator is live at:"
echo "  $URL"
echo ""
echo "Share that URL with others. Translations work as long as:"
echo "  1. Your Mac is running:  ollama serve"
echo "  2. Tunnel is active:     cloudflared tunnel --url http://localhost:11434"
