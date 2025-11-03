#!/bin/bash
set -e

pg_isready -h postgres -U user -d appdb
