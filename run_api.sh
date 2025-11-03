#!/bin/bash
# Script to run the API server

# Set environment variables
export EMBEDDING_WEIGHT=${EMBEDDING_WEIGHT:-0.5}
export MF_WEIGHT=${MF_WEIGHT:-0.5}
export S3_BUCKET_NAME=${S3_BUCKET_NAME:-recommender-models}

# Suppress OpenBLAS threading warning
export OPENBLAS_NUM_THREADS=1

# Run the server
echo "Starting Hybrid Recommender API..."
echo "Environment:"
echo "  EMBEDDING_WEIGHT: $EMBEDDING_WEIGHT"
echo "  MF_WEIGHT: $MF_WEIGHT"
echo "  S3_BUCKET_NAME: $S3_BUCKET_NAME"
echo ""

source venv/bin/activate
uvicorn src.api.app:app --host 0.0.0.0 --port 8000 --reload
