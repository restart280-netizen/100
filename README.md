# Hybrid Recommender System

A prototype hybrid recommender system for clauses/templates combining nearest-neighbor (embedding similarity) and implicit matrix factorization. Supports incremental updates on new feedback interactions with S3 persistence and versioning.

## Features

- **Hybrid Recommendation**: Combines embedding-based similarity with collaborative filtering (matrix factorization)
- **Incremental Updates**: Add new interactions without full model retraining
- **S3 Persistence**: Store and version models in S3 with metadata
- **REST API**: FastAPI endpoints for recommendations, training, and model management
- **Explainable**: Returns individual component scores with combined recommendations

## Architecture

### Components

1. **Embedding Recommender** (`embedding_recommender.py`)
   - Uses cosine similarity on template embeddings
   - Supports content-based recommendations
   - Fast nearest-neighbor search

2. **Matrix Factorization Recommender** (`mf_recommender.py`)
   - Uses `implicit` library for collaborative filtering
   - Supports ALS (Alternating Least Squares) and BPR algorithms
   - Incremental updates with partial iterations

3. **Hybrid Recommender** (`hybrid_recommender.py`)
   - Combines both approaches with configurable weights
   - Unified interface for training and inference
   - Model state management

4. **S3 Storage** (`storage.py`)
   - Versioned model persistence
   - Metadata tracking
   - List/load/delete operations

5. **REST API** (`api/app.py`)
   - Add templates and interactions
   - Get recommendations with explanations
   - Save/load models
   - Model version management

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

### 1. Run Evaluation Script

```bash
python evaluation/evaluate_recommender.py
```

This will:
- Generate sample data (templates and interactions)
- Train the hybrid recommender
- Demonstrate incremental updates
- Test persistence (if S3 available)
- Display scaling considerations

### 2. Run API Server

```bash
# Set environment variables (optional)
export S3_BUCKET_NAME=recommender-models
export S3_ENDPOINT_URL=http://localhost:9000  # for MinIO or localstack
export EMBEDDING_WEIGHT=0.5
export MF_WEIGHT=0.5

# Start the server
uvicorn src.api.app:app --reload --host 0.0.0.0 --port 8000
```

### 3. Use the API

```bash
# Health check
curl http://localhost:8000/health

# Add templates
curl -X POST http://localhost:8000/templates \
  -H "Content-Type: application/json" \
  -d '[{
    "template_id": "t1",
    "embedding": [0.1, 0.2, ...],
    "metadata": {"name": "Template 1"}
  }]'

# Add interactions
curl -X POST http://localhost:8000/interactions \
  -H "Content-Type: application/json" \
  -d '{
    "interactions": [{
      "user_id": "user_1",
      "template_id": "t1",
      "score": 5.0
    }],
    "incremental": false
  }'

# Get recommendations
curl -X POST http://localhost:8000/recommendations \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_1",
    "top_k": 10
  }'

# Save model
curl -X POST http://localhost:8000/model/save

# List versions
curl http://localhost:8000/model/versions
```

## API Endpoints

### POST /templates
Add templates with embeddings.

**Request:**
```json
[{
  "template_id": "string",
  "embedding": [float],
  "metadata": {}
}]
```

### POST /interactions
Add user-template interactions.

**Request:**
```json
{
  "interactions": [{
    "user_id": "string",
    "template_id": "string",
    "score": float
  }],
  "incremental": bool
}
```

### POST /recommendations
Get ranked recommendations with explanations.

**Request:**
```json
{
  "user_id": "string",
  "top_k": int,
  "exclude_ids": ["string"]
}
```

**Response:**
```json
[{
  "template_id": "string",
  "score": float,
  "explanation": {
    "mf_score": float,
    "embedding_score": float,
    "combined_score": float,
    "mf_weight": float,
    "embedding_weight": float
  },
  "metadata": {}
}]
```

### POST /model/save
Save current model to S3.

### POST /model/load
Load model from S3 by version.

### GET /model/versions
List all saved model versions.

### GET /model/info
Get current model information.

## Testing

```bash
pytest tests/ -v
```

Tests cover:
- Hybrid recommender functionality
- Incremental updates
- Score combination
- API endpoints
- Storage operations

## Configuration

### Environment Variables

- `S3_BUCKET_NAME`: S3 bucket for model storage (default: `recommender-models`)
- `S3_ENDPOINT_URL`: S3 endpoint URL (optional, for MinIO/localstack)
- `AWS_ACCESS_KEY_ID`: AWS access key
- `AWS_SECRET_ACCESS_KEY`: AWS secret key
- `EMBEDDING_WEIGHT`: Weight for embedding scores (default: `0.5`)
- `MF_WEIGHT`: Weight for MF scores (default: `0.5`)

### Model Parameters

```python
HybridRecommender(
    embedding_weight=0.5,      # Weight for embedding similarity
    mf_weight=0.5,             # Weight for matrix factorization
    mf_factors=50,             # Number of latent factors
    mf_regularization=0.01,    # Regularization strength
    mf_iterations=15,          # Training iterations
    storage=storage            # S3ModelStorage instance
)
```

## How It Works

### Training

1. **Initial Training**: Full matrix factorization on all interactions
2. **Embedding Index**: Build similarity index from template embeddings

### Recommendations

1. **MF Score**: Matrix factorization predictions for user-item pairs
2. **Embedding Score**: Cosine similarity between user profile and template embeddings
3. **Combined Score**: Weighted average of both scores

```
score = (mf_weight × mf_score) + (embedding_weight × embedding_score)
```

### Incremental Updates

1. Add new interactions to sparse matrix
2. Expand factor matrices for new users/items (random initialization)
3. Run partial ALS iterations (default: 3) instead of full retraining
4. Much faster than full retrain while maintaining quality

## Future Scaling Considerations

### Data Scaling
- **Vector Databases**: Use Pinecone, Milvus, or FAISS for large-scale embeddings
- **Distributed Storage**: Store factors in distributed systems (S3, Redis)
- **Streaming Ingestion**: Real-time interaction processing with Kafka/Kinesis

### Computational Scaling
- **Distributed Training**: Use Spark or Dask for large matrices
- **GPU Acceleration**: Leverage CUDA for matrix operations
- **Batch Processing**: Parallel recommendation generation

### Model Serving
- **Load Balancing**: Multiple API instances with auto-scaling
- **Caching**: Redis/Memcached for frequent queries
- **Pre-computation**: Cache recommendations for popular users
- **A/B Testing**: Framework for comparing model versions

### Incremental Learning
- **Online Learning**: SGD-based algorithms for continuous updates
- **Micro-batching**: Stream processing with Flink/Spark Streaming
- **Async Updates**: Separate service for background model updates

### Monitoring & Optimization
- **Quality Metrics**: Track precision, recall, diversity, coverage
- **Performance Metrics**: Latency, throughput, resource usage
- **Model Drift**: Detect and alert on quality degradation
- **Retraining Schedule**: Periodic full retrains to prevent drift

### Model Enhancements
- **Learned Weights**: Meta-learning for optimal weight combination
- **Additional Features**: Content features, context, temporal patterns
- **Bandit Algorithms**: Exploration-exploitation trade-offs
- **Deep Learning**: Neural networks for complex interaction patterns

## Project Structure

```
.
├── src/
│   ├── recommender/
│   │   ├── __init__.py
│   │   ├── models.py                    # Data models
│   │   ├── embedding_recommender.py     # Embedding-based recommendations
│   │   ├── mf_recommender.py           # Matrix factorization
│   │   ├── hybrid_recommender.py       # Main hybrid system
│   │   └── storage.py                  # S3 persistence
│   └── api/
│       ├── __init__.py
│       ├── app.py                      # FastAPI application
│       └── schemas.py                  # API schemas
├── tests/
│   ├── test_hybrid_recommender.py
│   ├── test_storage.py
│   └── test_api.py
├── evaluation/
│   └── evaluate_recommender.py         # Evaluation script
├── requirements.txt
└── README.md
```

## License

This is a prototype implementation for evaluation purposes.
