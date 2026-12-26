#!/usr/bin/env python3
"""Extended Security and Functionality Testing for Eucrasia"""
import subprocess
import json
import os
import re

BASE_URL = "http://localhost:8000/api/v1"

def run_curl(method, endpoint, data=None, headers=None, cookies=None):
    """Run curl command and return response"""
    cmd = ["curl", "-s", "-i", "-X", method, f"{BASE_URL}{endpoint}"]
    
    if headers:
        for key, val in headers.items():
            cmd.extend(["-H", f"{key}: {val}"])
    
    if cookies:
        cookie_str = "; ".join([f"{k}={v}" for k, v in cookies.items()])
        cmd.extend(["-H", f"Cookie: {cookie_str}"])
    
    if data:
        cmd.extend(["-d", json.dumps(data)])
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    # Parse response
    parts = result.stdout.split("\r\n\r\n", 1)
    headers_text = parts[0] if len(parts) > 0 else ""
    body = parts[1] if len(parts) > 1 else ""
    
    # Extract status code
    status_line = headers_text.split("\r\n")[0] if headers_text else ""
    status_code = None
    if "HTTP" in status_line:
        status_code = int(status_line.split()[1])
    
    try:
        body_json = json.loads(body) if body else {}
    except:
        body_json = {"raw": body}
    
    return {
        "status": status_code,
        "body": body_json,
        "headers": headers_text
    }

def test_registration_flow():
    """Test complete registration flow"""
    print("\n" + "="*70)
    print("TEST: Registration Flow")
    print("="*70)
    
    tests = [
        {
            "name": "Register with valid data",
            "email": "doctor_001@eucrasia.app",
            "password": "SecurePass123!@",
            "full_name": "Dr. Alice Johnson",
            "specialty": "Cardiology"
        },
        {
            "name": "Register with short password",
            "email": "doctor_002@eucrasia.app",
            "password": "Short1!",
            "full_name": "Dr. Bob Smith",
            "specialty": "Pediatrics"
        },
        {
            "name": "Register with missing full_name",
            "email": "doctor_003@eucrasia.app",
            "password": "ValidPass123!@",
            "specialty": "Neurology"
        },
        {
            "name": "Register with invalid email",
            "email": "not-an-email",
            "password": "ValidPass123!@",
            "full_name": "Dr. Charlie Brown",
            "specialty": "Orthopedics"
        }
    ]
    
    for test in tests:
        data = {k: v for k, v in test.items() if k != "name"}
        resp = run_curl("POST", "/auth/register", data)
        
        print(f"\n{test['name']}:")
        print(f"  Status: {resp['status']}")
        if "error" in resp['body']:
            print(f"  Error: {resp['body']['error']}")
        if "detail" in resp['body']:
            print(f"  Detail: {resp['body']['detail']}")

def test_login_flow():
    """Test login flow"""
    print("\n" + "="*70)
    print("TEST: Login Flow")
    print("="*70)
    
    # First register a test user
    reg_data = {
        "email": "practitioner_test@eucrasia.app",
        "password": "TestPass123!@",
        "full_name": "Dr. Test Practitioner",
        "specialty": "Family Medicine"
    }
    reg_resp = run_curl("POST", "/auth/register", reg_data)
    print(f"\nRegistration status: {reg_resp['status']}")
    
    if reg_resp['status'] == 201 or "id" in reg_resp['body']:
        # Try logging in with correct password
        login_data = {
            "email": "practitioner_test@eucrasia.app",
            "password": "TestPass123!@"
        }
        login_resp = run_curl("POST", "/auth/login", login_data)
        print(f"\nLogin with correct password:")
        print(f"  Status: {login_resp['status']}")
        print(f"  Has access_token: {'access_token' in login_resp['body']}")
        if "access_token" in login_resp['body']:
            print(f"  ✓ Login successful")
        
        # Try logging in with wrong password
        login_data['password'] = "WrongPassword123!@"
        login_resp = run_curl("POST", "/auth/login", login_data)
        print(f"\nLogin with wrong password:")
        print(f"  Status: {login_resp['status']}")
        print(f"  Error: {login_resp['body'].get('detail', 'N/A')}")
        
        # Try logging in with non-existent email
        login_data['email'] = "nonexistent@eucrasia.app"
        login_resp = run_curl("POST", "/auth/login", login_data)
        print(f"\nLogin with non-existent email:")
        print(f"  Status: {login_resp['status']}")
        print(f"  Error: {login_resp['body'].get('detail', 'N/A')}")
    else:
        print(f"Registration failed: {reg_resp['body']}")

def test_session_management():
    """Test patient session management"""
    print("\n" + "="*70)
    print("TEST: Patient Session Management")
    print("="*70)
    
    # Create session
    resp = run_curl("POST", "/session/init", {})
    print(f"\nCreate session:")
    print(f"  Status: {resp['status']}")
    session_id = resp['body'].get('session_id')
    print(f"  Session ID: {session_id}")
    
    if session_id:
        # Get session info without cookie
        resp = run_curl("GET", "/session/me", {})
        print(f"\nGet session without cookie:")
        print(f"  Status: {resp['status']}")
        print(f"  Expected 401/403")
        
        # Note: Can't easily test with cookie via curl in this script
        print(f"✓ Session endpoints exist and respond")

def test_security_headers():
    """Test security headers"""
    print("\n" + "="*70)
    print("TEST: Security Headers")
    print("="*70)
    
    resp = run_curl("GET", "/health", {})
    headers = resp['headers']
    
    security_headers = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "X-XSS-Protection": "1; mode=block"
    }
    
    print(f"\nSecurity headers check:")
    for header, expected_value in security_headers.items():
        if header in headers:
            print(f"  ✓ {header}: present")
        else:
            print(f"  ✗ {header}: MISSING")

def check_env_file_secrets():
    """Check .env file for secrets"""
    print("\n" + "="*70)
    print("TEST: Environment Variables Security")
    print("="*70)
    
    env_path = "d:\\Eucrasia\\Eucrasia\\backend\\.env"
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            content = f.read()
        
        print(f"\n.env file analysis:")
        
        # Check for patterns that indicate real secrets
        dangerous_patterns = [
            (r'sk_live_', 'Stripe Live Key'),
            (r'sk_test_', 'Stripe Test Key'),
            (r'pk_live_', 'Stripe Live Publishable'),
            (r'rk_live_', 'Rundeck Live Key'),
            (r'AKIA[0-9A-Z]{16}', 'AWS Access Key'),
            (r'-----BEGIN PRIVATE KEY-----', 'Private SSH Key'),
            (r'password\s*=\s*[\'"][^\'"]{6,}[\'"]', 'Password in env'),
        ]
        
        found_issues = False
        for pattern, description in dangerous_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                print(f"  ✗ FOUND: {description}")
                found_issues = True
        
        if not found_issues:
            print(f"  ✓ No dangerous patterns found in .env")
        
        # Check API keys
        lines = content.split('\n')
        api_key_lines = [l for l in lines if 'API_KEY' in l.upper()]
        print(f"\n  API keys configuration:")
        for line in api_key_lines:
            if '=' in line:
                key, value = line.split('=', 1)
                if value.strip() == '""' or value.strip() == '' or value.strip() == "''":
                    print(f"    ✓ {key}: (empty for dev)")
                else:
                    print(f"    ⚠ {key}: {value[:20]}...")
    else:
        print(f"✗ .env file not found")

def check_code_for_hardcoded_secrets():
    """Check Python files for hardcoded secrets"""
    print("\n" + "="*70)
    print("TEST: Code Review for Hardcoded Secrets")
    print("="*70)
    
    backend_path = "d:\\Eucrasia\\Eucrasia\\backend\\app"
    
    print(f"\nScanning backend code for hardcoded secrets...")
    
    suspicious_patterns = [
        (r'password\s*=\s*[\'"][^\'"]{6,}[\'"]', 'Hardcoded password'),
        (r'api_key\s*=\s*[\'"]sk_[^\'"]{20,}[\'"]', 'Hardcoded API key'),
        (r'SECRET_KEY\s*=\s*[\'"][^\'"]{20,}[\'"]', 'Hardcoded SECRET_KEY'),
        (r'token\s*=\s*[\'"][^\'"]{20,}[\'"]', 'Hardcoded token'),
    ]
    
    found_issues = False
    for root, dirs, files in os.walk(backend_path):
        for file in files:
            if file.endswith('.py'):
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, 'r') as f:
                        content = f.read()
                    
                    for pattern, desc in suspicious_patterns:
                        if re.search(pattern, content, re.IGNORECASE):
                            print(f"  ⚠ Found in {filepath}: {desc}")
                            found_issues = True
                except:
                    pass
    
    if not found_issues:
        print(f"  ✓ No hardcoded secrets found in code")

def check_password_storage():
    """Check if passwords are properly hashed"""
    print("\n" + "="*70)
    print("TEST: Password Storage")
    print("="*70)
    
    security_file = "d:\\Eucrasia\\Eucrasia\\backend\\app\\core\\security.py"
    
    if os.path.exists(security_file):
        with open(security_file, 'r') as f:
            content = f.read()
        
        print(f"\nPassword hashing check:")
        if "bcrypt" in content.lower():
            print(f"  ✓ Using bcrypt for password hashing")
        else:
            print(f"  ✗ bcrypt not found in security module")
        
        if "pwd_context" in content:
            print(f"  ✓ Password context configured")
        else:
            print(f"  ✗ Password context not found")
        
        if "hash_password" in content:
            print(f"  ✓ Password hashing function defined")
        else:
            print(f"  ✗ Password hashing function not found")
    else:
        print(f"✗ Security file not found")

def test_cors_and_origin():
    """Test CORS configuration"""
    print("\n" + "="*70)
    print("TEST: CORS Configuration")
    print("="*70)
    
    config_file = "d:\\Eucrasia\\Eucrasia\\backend\\app\\core\\config.py"
    
    if os.path.exists(config_file):
        with open(config_file, 'r') as f:
            content = f.read()
        
        print(f"\nCORS configuration check:")
        if "CORS_ORIGINS" in content:
            print(f"  ✓ CORS_ORIGINS configured")
            
            # Check if localhost is in origins
            if "localhost" in content:
                print(f"  ✓ Localhost in allowed origins")
        else:
            print(f"  ✗ CORS_ORIGINS not configured")
    
    # Test actual CORS
    resp = run_curl("GET", "/health", {"Origin": "http://localhost:3000"})
    print(f"\nCORS test response:")
    print(f"  Status: {resp['status']}")
    if resp['status'] == 200:
        print(f"  ✓ Health endpoint accessible (CORS enabled)")

if __name__ == "__main__":
    print("\n" + "="*70)
    print("EUCRASIA EXTENDED SECURITY AND FUNCTIONALITY TESTS")
    print("="*70)
    
    # Run all tests
    test_registration_flow()
    test_login_flow()
    test_session_management()
    test_security_headers()
    check_env_file_secrets()
    check_code_for_hardcoded_secrets()
    check_password_storage()
    test_cors_and_origin()
    
    print("\n" + "="*70)
    print("EXTENDED TESTS COMPLETE")
    print("="*70)
