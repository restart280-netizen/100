#!/bin/bash

set -e

echo "=========================================="
echo "RAG API Load Testing Suite"
echo "=========================================="
echo ""

HOST="${HOST:-http://localhost:8000}"
RESULTS_DIR="./locust-results"
mkdir -p "$RESULTS_DIR"

echo "Testing against: $HOST"
echo "Results directory: $RESULTS_DIR"
echo ""

echo "1. Running HOT PATH test (cached data, high concurrency)..."
echo "   Expected: High cache hit rate, P95 < 1.5s"
locust -f locustfile.py \
    --tags hot \
    --headless \
    --host "$HOST" \
    --users 100 \
    --spawn-rate 10 \
    --run-time 60s \
    --html "$RESULTS_DIR/hot-path-report.html" \
    --csv "$RESULTS_DIR/hot-path"

echo ""
echo "2. Running WARM PATH test (partial cache, moderate concurrency)..."
echo "   Expected: Moderate cache hit rate, P95 < 1.5s"
locust -f locustfile.py \
    --tags warm \
    --headless \
    --host "$HOST" \
    --users 50 \
    --spawn-rate 5 \
    --run-time 60s \
    --html "$RESULTS_DIR/warm-path-report.html" \
    --csv "$RESULTS_DIR/warm-path"

echo ""
echo "3. Running COLD PATH test (no cache, low concurrency)..."
echo "   Expected: Low cache hit rate, P95 should still be < 1.5s"
locust -f locustfile.py \
    --tags cold \
    --headless \
    --host "$HOST" \
    --users 20 \
    --spawn-rate 2 \
    --run-time 60s \
    --html "$RESULTS_DIR/cold-path-report.html" \
    --csv "$RESULTS_DIR/cold-path"

echo ""
echo "4. Running MIXED WORKLOAD test..."
echo "   Expected: Realistic mix, P95 < 1.5s"
locust -f locustfile.py \
    --headless \
    --host "$HOST" \
    --users 75 \
    --spawn-rate 7 \
    --run-time 120s \
    --html "$RESULTS_DIR/mixed-workload-report.html" \
    --csv "$RESULTS_DIR/mixed-workload"

echo ""
echo "=========================================="
echo "Load tests completed!"
echo "=========================================="
echo ""
echo "Reports available in: $RESULTS_DIR"
echo ""
echo "View HTML reports:"
echo "  - Hot path:      $RESULTS_DIR/hot-path-report.html"
echo "  - Warm path:     $RESULTS_DIR/warm-path-report.html"
echo "  - Cold path:     $RESULTS_DIR/cold-path-report.html"
echo "  - Mixed workload: $RESULTS_DIR/mixed-workload-report.html"
echo ""
