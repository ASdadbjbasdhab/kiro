#!/usr/bin/env python3
"""
Quick test script to verify the local application is working correctly.
"""

import requests
import json
import time
import sys

def test_application():
    """Test the running application."""
    base_url = "http://127.0.0.1:8000"
    
    print("🧪 Testing Kiro Account Manager...")
    print("=" * 50)
    
    # Test 1: Health Check
    print("1. Testing health endpoint...")
    try:
        response = requests.get(f"{base_url}/health", timeout=5)
        if response.status_code == 200:
            health_data = response.json()
            print(f"   ✅ Health check passed: {health_data}")
        else:
            print(f"   ❌ Health check failed: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Cannot connect to application: {e}")
        print("   💡 Make sure the application is running with: python run_local.py")
        return False
    
    # Test 2: Main Page
    print("2. Testing main page...")
    try:
        response = requests.get(base_url, timeout=5)
        if response.status_code == 200 and "Kiro Account Manager" in response.text:
            print("   ✅ Main page loads correctly")
        else:
            print(f"   ❌ Main page failed: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Main page request failed: {e}")
        return False
    
    # Test 3: Check if sample JSON file exists
    print("3. Checking sample data file...")
    try:
        with open('protoncodex000_2026-05-09.json', 'r', encoding='utf-8') as f:
            sample_data = json.load(f)
            print(f"   ✅ Sample JSON file found with {len(sample_data)} accounts")
    except FileNotFoundError:
        print("   ⚠️  Sample JSON file not found (protoncodex000_2026-05-09.json)")
        print("   💡 You can still test by uploading your own JSON file")
    except (json.JSONDecodeError, UnicodeDecodeError):
        print("   ⚠️  Sample JSON file has encoding issues")
        print("   💡 You can still test by uploading your own JSON file")
    
    print("\n" + "=" * 50)
    print("🎉 Application is running successfully!")
    print(f"🌐 Open your browser and go to: {base_url}")
    print("📝 Upload JSON files to test account management")
    print("🔑 Generate API keys for account connections")
    print("\n💡 Tips:")
    print("   - Use the sample JSON file for testing")
    print("   - Check the browser console for any errors")
    print("   - All operations are logged to the console")
    
    return True

if __name__ == '__main__':
    success = test_application()
    sys.exit(0 if success else 1)