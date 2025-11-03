# Contributing to Hybrid Recommender System

## Development Setup

### Prerequisites
- Python 3.12+
- Virtual environment
- Git

### Initial Setup

```bash
# Clone repository
git clone <repository-url>
cd <repository-name>

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Project Structure

```
.
├── src/
│   ├── recommender/        # Core recommendation engine
│   │   ├── models.py              # Data models
│   │   ├── embedding_recommender.py
│   │   ├── mf_recommender.py
│   │   ├── hybrid_recommender.py
│   │   └── storage.py
│   └── api/               # REST API
│       ├── app.py
│       └── schemas.py
├── tests/                 # Unit and integration tests
├── evaluation/            # Evaluation scripts and results
├── data/                 # Sample data (not in repo)
└── docs/                 # Additional documentation
```

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_hybrid_recommender.py -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html
```

## Code Style

- Follow PEP 8
- Use type hints
- Document public methods
- Keep functions focused and small

## Adding New Features

1. Create a feature branch
2. Write tests first (TDD)
3. Implement feature
4. Ensure all tests pass
5. Update documentation
6. Submit pull request

## Running the API Locally

```bash
# Option 1: Using the script
./run_api.sh

# Option 2: Directly
source venv/bin/activate
export OPENBLAS_NUM_THREADS=1
uvicorn src.api.app:app --reload
```

## Testing the API

```bash
# Using curl
curl http://localhost:8000/health

# Using httpie (if installed)
http GET http://localhost:8000/health

# Using Python requests
python -c "import requests; print(requests.get('http://localhost:8000/health').json())"
```

## Debugging

Set log level in environment:
```bash
export LOG_LEVEL=DEBUG
```

Enable verbose output:
```bash
python -m pdb evaluation/evaluate_recommender.py
```

## Performance Profiling

```python
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# Your code here
recommender.get_recommendations("user_1", top_k=10)

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative')
stats.print_stats(20)
```

## Common Issues

### OpenBLAS Warning
Set environment variable:
```bash
export OPENBLAS_NUM_THREADS=1
```

### S3 Connection Issues
For local testing with MinIO:
```bash
docker run -p 9000:9000 -p 9001:9001 \
  -e MINIO_ROOT_USER=minioadmin \
  -e MINIO_ROOT_PASSWORD=minioadmin \
  minio/minio server /data --console-address ":9001"

export S3_ENDPOINT_URL=http://localhost:9000
export AWS_ACCESS_KEY_ID=minioadmin
export AWS_SECRET_ACCESS_KEY=minioadmin
```

## Release Process

1. Update version in `__version__.py`
2. Update CHANGELOG.md
3. Run full test suite
4. Tag release: `git tag v1.0.0`
5. Push tags: `git push --tags`

## Getting Help

- Check documentation in `README.md`
- Review evaluation results in `evaluation/EVALUATION.md`
- Open an issue for bugs
- Join discussions for questions
