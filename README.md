# AI Legal Assistant

An AI-powered legal assistant built with Python 3.11.

## Features

- AI-powered legal document analysis
- Vector search with FAISS
- Redis caching for performance
- REST API for integration

## Prerequisites

- Python 3.11+
- Poetry 1.7.1+
- Docker and Docker Compose (optional, for containerized deployment)

## Development Setup

### 1. Install Dependencies

```bash
# Install Poetry if you haven't already
curl -sSL https://install.python-poetry.org | python3 -

# Install project dependencies
poetry install
```

### 2. Set up Pre-commit Hooks

```bash
poetry run pre-commit install
```

### 3. Run Tests

```bash
# Run all tests
make test

# Run tests with coverage
make test-cov
```

### 4. Linting and Type Checking

```bash
# Run linter
make lint

# Format code
make format

# Run type checker
make type-check
```

## Project Structure

```
.
├── src/
│   └── ai_legal_assistant/    # Main application package
├── tests/                     # Test files
├── .github/
│   └── workflows/             # CI/CD workflows
├── Dockerfile                 # Docker configuration
├── docker-compose.yml         # Docker Compose configuration
├── pyproject.toml             # Poetry configuration and dependencies
├── Makefile                   # Common development tasks
└── README.md                  # This file
```

## Docker Deployment

### Build the Docker Image

```bash
make docker-build
```

### Run with Docker Compose

```bash
# Start all services (app, Redis, FAISS placeholder)
make docker-up

# Stop all services
make docker-down
```

The Docker Compose stack includes:
- **app**: The main AI legal assistant application
- **redis**: Redis cache for session and data management
- **faiss**: Placeholder service for FAISS vector search

## Available Make Targets

- `make help` - Show all available targets
- `make install` - Install dependencies using Poetry
- `make lint` - Run Ruff linter
- `make format` - Format code with Ruff
- `make type-check` - Run MyPy type checker
- `make test` - Run pytest
- `make test-cov` - Run pytest with coverage report
- `make clean` - Remove build artifacts and cache files
- `make build` - Build the project with Poetry
- `make docker-build` - Build Docker image
- `make docker-up` - Start Docker Compose services
- `make docker-down` - Stop Docker Compose services

## CI/CD

The project uses GitHub Actions for continuous integration. On every push and pull request, the pipeline:

1. Runs Ruff linter
2. Checks code formatting
3. Runs MyPy type checker
4. Executes pytest with coverage

## Development Workflow

1. Create a new branch for your feature/fix
2. Make your changes
3. Run `make lint` and `make type-check` to ensure code quality
4. Run `make test` to verify tests pass
5. Commit your changes (pre-commit hooks will run automatically)
6. Push and create a pull request

## Code Style

This project uses:
- **Ruff** for linting and formatting (100 character line length)
- **MyPy** for static type checking (strict mode)
- **pytest** for testing with coverage requirements

## License

TBD

## Contributing

TBD
