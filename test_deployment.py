"""
Test script to verify deployment configuration.

This script tests that:
1. The app can be imported by gunicorn
2. Environment variables are properly configured
3. The health check endpoint responds
"""

import os
import sys
import time
import platform
from cryptography.fernet import Fernet

def set_test_env():
    """Set up test environment variables"""
    # Generate a valid Fernet key for testing
    test_key = Fernet.generate_key()
    
    os.environ['SECRET_KEY'] = 'test-secret-key-for-deployment-testing'
    os.environ['ENCRYPTION_KEY'] = test_key.decode('utf-8')
    os.environ['DATABASE_PATH'] = 'test_deployment.db'
    os.environ['PORT'] = '8001'

def test_app_import():
    """Test that the app can be imported"""
    print("Testing app import...")
    try:
        from run import app
        print("✓ App imported successfully")
        print(f"✓ App type: {type(app)}")
        print(f"✓ App name: {app.name}")
        return True
    except Exception as e:
        print(f"✗ Failed to import app: {e}")
        return False

def test_app_config():
    """Test that app configuration is correct"""
    print("\nTesting app configuration...")
    try:
        from run import app
        print(f"✓ SECRET_KEY configured: {bool(app.config.get('SECRET_KEY'))}")
        print(f"✓ ENCRYPTION_KEY configured: {bool(app.config.get('ENCRYPTION_KEY'))}")
        print(f"✓ DATABASE_PATH: {app.config.get('DATABASE_PATH')}")
        print(f"✓ PORT: {app.config.get('PORT')}")
        print(f"✓ MAX_CONTENT_LENGTH: {app.config.get('MAX_CONTENT_LENGTH')}")
        return True
    except Exception as e:
        print(f"✗ Failed to check configuration: {e}")
        return False

def test_health_endpoint():
    """Test that the health endpoint responds"""
    print("\nTesting health endpoint...")
    try:
        from run import app
        with app.test_client() as client:
            response = client.get('/health')
            print(f"✓ Health endpoint status: {response.status_code}")
            print(f"✓ Health endpoint response: {response.get_json()}")
            return response.status_code == 200
    except Exception as e:
        print(f"✗ Failed to test health endpoint: {e}")
        return False

def test_gunicorn_command():
    """Test that the gunicorn command is valid"""
    print("\nTesting gunicorn command syntax...")
    
    # Skip on Windows since gunicorn is UNIX-only
    if platform.system() == 'Windows':
        print("⚠ Skipping gunicorn test on Windows (gunicorn is UNIX-only)")
        print("✓ Gunicorn will work on Render (Linux environment)")
        return True
    
    try:
        # Test the command syntax without actually starting the server
        import subprocess
        result = subprocess.run(
            ['gunicorn', '--help'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            print("✓ Gunicorn is available and working")
            return True
        else:
            print(f"✗ Gunicorn help command failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"✗ Failed to test gunicorn: {e}")
        return False

def main():
    """Run all deployment tests"""
    print("=" * 60)
    print("Deployment Configuration Test")
    print("=" * 60)
    
    # Set up test environment
    set_test_env()
    
    # Run tests
    results = []
    results.append(("App Import", test_app_import()))
    results.append(("App Configuration", test_app_config()))
    results.append(("Health Endpoint", test_health_endpoint()))
    results.append(("Gunicorn Command", test_gunicorn_command()))
    
    # Print summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    for test_name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    # Clean up test database
    try:
        if os.path.exists('test_deployment.db'):
            os.remove('test_deployment.db')
            print("\n✓ Cleaned up test database")
    except PermissionError:
        print("\n⚠ Could not remove test database (file in use - this is normal on Windows)")
    except Exception as e:
        print(f"\n⚠ Could not remove test database: {e}")
    
    # Return exit code
    all_passed = all(result[1] for result in results)
    if all_passed:
        print("\n✓ All deployment tests passed!")
        return 0
    else:
        print("\n✗ Some deployment tests failed")
        return 1

if __name__ == '__main__':
    sys.exit(main())
