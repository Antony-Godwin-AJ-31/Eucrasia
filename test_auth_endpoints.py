#!/usr/bin/env python3
"""Test script for authentication endpoints"""
import subprocess
import json
import sys
import time

BASE_URL = "http://localhost:8000/api/v1"

def test_health():
    """Test health endpoint"""
    print("\n=== TESTING HEALTH ENDPOINT ===")
    result = subprocess.run(
        ["curl", "-s", "-X", "GET", f"{BASE_URL}/health"],
        capture_output=True,
        text=True
    )
    try:
        data = json.loads(result.stdout)
        print(f"✓ Health endpoint works: {data.get('status')}")
        return True
    except:
        print(f"✗ Health endpoint failed: {result.stdout}")
        return False

def test_register():
    """Test registration endpoint"""
    print("\n=== TESTING REGISTRATION ENDPOINT ===")
    payload = {
        "email": "test_doctor_001@eucrasia.app",
        "password": "SecurePassword123!",
        "full_name": "Dr. Test Physician",
        "specialty": "Internal Medicine"
    }
    
    result = subprocess.run(
        ["curl", "-s", "-X", "POST", f"{BASE_URL}/auth/register",
         "-H", "Content-Type: application/json",
         "-d", json.dumps(payload)],
        capture_output=True,
        text=True
    )
    
    print(f"Response: {result.stdout}")
    try:
        data = json.loads(result.stdout)
        if "id" in data:
            print(f"✓ Registration succeeded: {data['id']}")
            return data['id'], data['email']
        elif "detail" in data:
            if "already registered" in str(data['detail']):
                print(f"✓ Registration failed as expected (email exists)")
                return None, payload['email']
            else:
                print(f"✗ Registration error: {data['detail']}")
                return None, None
        return None, None
    except:
        print(f"✗ Failed to parse response: {result.stdout}")
        return None, None

def test_login(email, password):
    """Test login endpoint"""
    print("\n=== TESTING LOGIN ENDPOINT ===")
    payload = {
        "email": email,
        "password": password
    }
    
    result = subprocess.run(
        ["curl", "-s", "-X", "POST", f"{BASE_URL}/auth/login",
         "-H", "Content-Type: application/json",
         "-d", json.dumps(payload)],
        capture_output=True,
        text=True
    )
    
    print(f"Response: {result.stdout}")
    try:
        data = json.loads(result.stdout)
        if "access_token" in data:
            print(f"✓ Login succeeded - got access token")
            return data.get('access_token')
        elif "detail" in data:
            print(f"✗ Login failed: {data['detail']}")
            return None
        else:
            print(f"✗ Unexpected response: {data}")
            return None
    except:
        print(f"✗ Failed to parse response: {result.stdout}")
        return None

def test_invalid_login():
    """Test login with invalid credentials"""
    print("\n=== TESTING INVALID LOGIN ===")
    payload = {
        "email": "nonexistent@eucrasia.app",
        "password": "WrongPassword123!"
    }
    
    result = subprocess.run(
        ["curl", "-s", "-X", "POST", f"{BASE_URL}/auth/login",
         "-H", "Content-Type: application/json",
         "-d", json.dumps(payload)],
        capture_output=True,
        text=True
    )
    
    print(f"Response: {result.stdout}")
    try:
        data = json.loads(result.stdout)
        if "detail" in data:
            print(f"✓ Invalid login rejected: {data['detail']}")
            return True
        else:
            print(f"✗ Unexpected response: {data}")
            return False
    except:
        print(f"✗ Failed to parse response: {result.stdout}")
        return False

def test_get_current():
    """Test get current practitioner endpoint"""
    print("\n=== TESTING GET /me ENDPOINT (UNAUTHENTICATED) ===")
    result = subprocess.run(
        ["curl", "-s", "-X", "GET", f"{BASE_URL}/auth/me"],
        capture_output=True,
        text=True
    )
    
    print(f"Response: {result.stdout}")
    try:
        data = json.loads(result.stdout)
        if "detail" in data and "authenticated" in str(data['detail']).lower():
            print(f"✓ Unauthenticated request properly rejected")
            return True
        else:
            print(f"✗ Unexpected response: {data}")
            return False
    except:
        print(f"✗ Failed to parse response: {result.stdout}")
        return False

if __name__ == "__main__":
    print("="*60)
    print("EUCRASIA AUTHENTICATION ENDPOINT TEST")
    print("="*60)
    
    # Test health first
    if not test_health():
        print("\n⚠ Backend not responding. Exiting.")
        sys.exit(1)
    
    # Test registration
    user_id, email = test_register()
    
    # Test invalid login
    test_invalid_login()
    
    # Test unauthenticated /me request
    test_get_current()
    
    print("\n" + "="*60)
    print("AUTHENTICATION TESTS COMPLETE")
    print("="*60)
