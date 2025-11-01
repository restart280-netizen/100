#!/usr/bin/env python3
"""Simple test script for Admin API."""

import asyncio
import httpx
import json
import os
from datetime import datetime

# Test configuration
BASE_URL = "http://localhost:8000"
ADMIN_TOKEN = "test-admin-token"
API_PREFIX = "/api/v1"


async def test_health_check():
    """Test health check endpoint."""
    print("Testing health check...")
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/health")
        print(f"Health check status: {response.status_code}")
        print(f"Health check response: {response.text}")
        return response.status_code == 200


async def test_api_info():
    """Test API info endpoint."""
    print("\nTesting API info...")
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}{API_PREFIX}/info")
        print(f"API info status: {response.status_code}")
        print(f"API info response: {response.text}")
        return response.status_code == 200


async def test_channels_crud():
    """Test channels CRUD operations."""
    print("\nTesting channels CRUD...")
    
    headers = {"Authorization": f"Bearer {ADMIN_TOKEN}"}
    
    async with httpx.AsyncClient() as client:
        # Test creating a channel
        channel_data = {
            "name": "test-channel",
            "description": "Test channel for API testing",
            "platform": "slack",
            "config": {"webhook_url": "https://hooks.slack.com/test"},
            "is_active": True
        }
        
        print("Creating channel...")
        response = await client.post(
            f"{BASE_URL}{API_PREFIX}/channels/",
            json=channel_data,
            headers=headers
        )
        print(f"Create channel status: {response.status_code}")
        
        if response.status_code == 201:
            channel = response.json()
            channel_id = channel["id"]
            print(f"Created channel: {channel}")
            
            # Test getting the channel
            print("\nGetting channel...")
            response = await client.get(
                f"{BASE_URL}{API_PREFIX}/channels/{channel_id}",
                headers=headers
            )
            print(f"Get channel status: {response.status_code}")
            print(f"Get channel response: {response.text}")
            
            # Test updating the channel
            print("\nUpdating channel...")
            update_data = {"description": "Updated description"}
            response = await client.put(
                f"{BASE_URL}{API_PREFIX}/channels/{channel_id}",
                json=update_data,
                headers=headers
            )
            print(f"Update channel status: {response.status_code}")
            print(f"Update channel response: {response.text}")
            
            # Test listing channels
            print("\nListing channels...")
            response = await client.get(
                f"{BASE_URL}{API_PREFIX}/channels/",
                headers=headers
            )
            print(f"List channels status: {response.status_code}")
            print(f"List channels response: {response.text}")
            
            # Test deleting the channel
            print("\nDeleting channel...")
            response = await client.delete(
                f"{BASE_URL}{API_PREFIX}/channels/{channel_id}",
                headers=headers
            )
            print(f"Delete channel status: {response.status_code}")
            
            return True
        else:
            print(f"Failed to create channel: {response.text}")
            return False


async def test_filter_templates_crud():
    """Test filter templates CRUD operations."""
    print("\nTesting filter templates CRUD...")
    
    headers = {"Authorization": f"Bearer {ADMIN_TOKEN}"}
    
    async with httpx.AsyncClient() as client:
        # Test creating a filter template
        template_data = {
            "name": "director-template",
            "description": "Filter template for directors",
            "role": "director",
            "filter_schema": {
                "keywords": ["urgent", "important"],
                "channels": ["#alerts", "#management"],
                "priority": "high"
            },
            "is_active": True
        }
        
        print("Creating filter template...")
        response = await client.post(
            f"{BASE_URL}{API_PREFIX}/filters/templates/",
            json=template_data,
            headers=headers
        )
        print(f"Create template status: {response.status_code}")
        
        if response.status_code == 201:
            template = response.json()
            template_id = template["id"]
            print(f"Created template: {template}")
            
            # Test getting the template
            print("\nGetting filter template...")
            response = await client.get(
                f"{BASE_URL}{API_PREFIX}/filters/templates/{template_id}",
                headers=headers
            )
            print(f"Get template status: {response.status_code}")
            print(f"Get template response: {response.text}")
            
            # Test getting templates by role
            print("\nGetting templates by role...")
            response = await client.get(
                f"{BASE_URL}{API_PREFIX}/filters/templates/role/director",
                headers=headers
            )
            print(f"Get templates by role status: {response.status_code}")
            print(f"Get templates by role response: {response.text}")
            
            # Test listing roles
            print("\nListing roles...")
            response = await client.get(
                f"{BASE_URL}{API_PREFIX}/filters/templates/roles",
                headers=headers
            )
            print(f"List roles status: {response.status_code}")
            print(f"List roles response: {response.text}")
            
            # Test deleting the template
            print("\nDeleting filter template...")
            response = await client.delete(
                f"{BASE_URL}{API_PREFIX}/filters/templates/{template_id}",
                headers=headers
            )
            print(f"Delete template status: {response.status_code}")
            
            return True
        else:
            print(f"Failed to create template: {response.text}")
            return False


async def main():
    """Run all tests."""
    print("Starting Admin API tests...")
    print(f"Base URL: {BASE_URL}")
    print(f"Admin Token: {ADMIN_TOKEN}")
    
    # Set environment variables for testing
    os.environ["ADMIN_TOKEN"] = ADMIN_TOKEN
    os.environ["DATABASE_URL"] = "sqlite:///./test_admin.db"
    os.environ["REDIS_URL"] = "redis://localhost:6379"
    
    tests = [
        ("Health Check", test_health_check),
        ("API Info", test_api_info),
        ("Channels CRUD", test_channels_crud),
        ("Filter Templates CRUD", test_filter_templates_crud),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results.append((test_name, result))
            print(f"\n✅ {test_name}: {'PASSED' if result else 'FAILED'}")
        except Exception as e:
            results.append((test_name, False))
            print(f"\n❌ {test_name}: FAILED - {str(e)}")
    
    print("\n" + "="*50)
    print("TEST SUMMARY")
    print("="*50)
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed!")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")


if __name__ == "__main__":
    asyncio.run(main())
