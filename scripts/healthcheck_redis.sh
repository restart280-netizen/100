#!/bin/bash
set -e

redis-cli -h redis ping | grep -q PONG
