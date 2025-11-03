#!/usr/bin/env python3
"""
Example script to demonstrate the observability stack.
This script makes various API calls to generate traces, metrics, and logs.
"""

import time
import requests
import json


BASE_URL = "http://localhost:8000"


def print_section(title):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60 + "\n")


def main():
    print_section("Observability Stack Demo")
    
    print("Starting demo... Make sure the application is running:")
    print("  python -m uvicorn app.main:app --reload\n")
    
    try:
        # Test health endpoint
        print_section("1. Health Check")
        response = requests.get(f"{BASE_URL}/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}\n")
        
        # Test ingestion endpoint
        print_section("2. Ingestion Job")
        ingestion_data = {
            "job_id": "demo-job-001",
            "records": [
                {"id": 1, "name": "Record 1", "value": 100},
                {"id": 2, "name": "Record 2", "value": 200},
                {"id": 3, "name": "Record 3", "value": 300}
            ]
        }
        response = requests.post(f"{BASE_URL}/ingestion/jobs", json=ingestion_data)
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}\n")
        
        # Test bot interaction
        print_section("3. Bot Interaction")
        bot_data = {
            "interaction_type": "message",
            "user_id": "demo-user-123",
            "message": "Hello, this is a demo message!"
        }
        response = requests.post(f"{BASE_URL}/bot/interact", json=bot_data)
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}\n")
        
        # Generate multiple requests for SLO data
        print_section("4. Generating Traffic for SLO Metrics")
        print("Making 20 requests to generate SLO data...")
        for i in range(20):
            requests.get(f"{BASE_URL}/health")
            time.sleep(0.1)
        print("Done!\n")
        
        # Get SLO metrics
        print_section("5. SLO Metrics")
        response = requests.get(f"{BASE_URL}/metrics/slo")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}\n")
        
        # Get Prometheus metrics (sample)
        print_section("6. Prometheus Metrics (Sample)")
        response = requests.get(f"{BASE_URL}/metrics/prometheus")
        print(f"Status: {response.status_code}")
        lines = response.text.split('\n')
        print("Sample metrics (first 30 lines):")
        for line in lines[:30]:
            if line and not line.startswith('#'):
                print(f"  {line}")
        print(f"  ... ({len(lines)} total lines)\n")
        
        print_section("Demo Complete!")
        print("Check the following:")
        print("  1. Console logs (JSON format)")
        print("  2. Prometheus metrics: http://localhost:8000/metrics/prometheus")
        print("  3. SLO metrics: http://localhost:8000/metrics/slo")
        print("  4. API docs: http://localhost:8000/docs")
        
        if requests.get(f"{BASE_URL}/").json().get("message"):
            print("\n✅ Application is running and responding correctly!")
        
    except requests.exceptions.ConnectionError:
        print("❌ Error: Could not connect to the application.")
        print("   Please make sure the application is running:")
        print("   python -m uvicorn app.main:app --reload")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()
