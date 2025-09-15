#!/usr/bin/env python3
"""
Test script for Render deployment
"""
import requests
import json
import time

# Replace with your actual Render URL
RENDER_URL = "https://your-app-name.onrender.com"  # Update this with your actual URL

# Test Redis connection specifically
REDIS_URL = "redis://red-d346mtjuibrs73b5bn50:6379"

def test_render_deployment():
    """Test the deployed application on Render"""
    
    print("🧪 Testing Code Review Agent on Render...")
    print(f"📍 URL: {RENDER_URL}")
    
    try:
        # Test 1: Health check
        print("\n1️⃣ Testing health endpoint...")
        health_response = requests.get(f"{RENDER_URL}/health", timeout=30)
        print(f"Status: {health_response.status_code}")
        print(f"Response: {health_response.json()}")
        
        if health_response.status_code != 200:
            print("❌ Health check failed!")
            return
        
        # Test 2: Root endpoint  
        print("\n2️⃣ Testing root endpoint...")
        root_response = requests.get(f"{RENDER_URL}/", timeout=30)
        print(f"Status: {root_response.status_code}")
        print(f"Response: {root_response.json()}")
        
        # Test 3: Start PR analysis
        print("\n3️⃣ Testing PR analysis...")
        pr_data = {
            "repo_url": "https://github.com/octocat/Hello-World",
            "pr_number": 1
        }
        
        analysis_response = requests.post(
            f"{RENDER_URL}/analyze-pr",
            json=pr_data,
            timeout=30
        )
        
        print(f"Status: {analysis_response.status_code}")
        analysis_result = analysis_response.json()
        print(f"Response: {analysis_result}")
        
        if analysis_response.status_code == 200:
            task_id = analysis_result.get("task_id")
            print(f"✅ Task started with ID: {task_id}")
            
            # Test 4: Check task status
            print("\n4️⃣ Checking task status...")
            time.sleep(5)  # Wait a bit
            
            status_response = requests.get(
                f"{RENDER_URL}/status/{task_id}",
                timeout=30
            )
            print(f"Status: {status_response.status_code}")
            print(f"Response: {status_response.json()}")
            
        print("\n✅ Render deployment test completed!")
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    test_render_deployment()
