#!/bin/bash
set -e

curl -f http://localhost:8001/health || exit 1
