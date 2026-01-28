import requests
import json

BASE_URL = "http://localhost:8082"

def test_health():
    print("\n=== Testing Health Check ===")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")

def test_oauth_metadata():
    print("\n=== Testing OAuth Metadata ===")
    response = requests.get(f"{BASE_URL}/.well-known/oauth-authorization-server")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

def test_mcp_initialize():
    print("\n=== Testing MCP Initialize (No Auth) ===")
    payload = {
        "jsonrpc": "2.0",
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "test-client",
                "version": "1.0.0"
            }
        },
        "id": 1
    }
    response = requests.post(f"{BASE_URL}/mcp", json=payload)
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

def test_mcp_tools_list():
    print("\n=== Testing MCP Tools List (No Auth) ===")
    payload = {
        "jsonrpc": "2.0",
        "method": "tools/list",
        "id": 2
    }
    response = requests.post(f"{BASE_URL}/mcp", json=payload)
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

def test_oauth_flow():
    print("\n=== Testing OAuth Flow ===")
    
    print("\n1. Getting authorization code...")
    auth_response = requests.get(
        f"{BASE_URL}/authorize",
        params={
            "client_id": "test-client",
            "redirect_uri": "http://localhost:3000/auth-callback",
            "response_type": "code",
            "state": "test-state-123"
        },
        allow_redirects=False
    )
    print(f"Status: {auth_response.status_code}")
    
    if auth_response.status_code == 302:
        location = auth_response.headers.get("Location")
        print(f"Redirect Location: {location}")
        
        code = location.split("code=")[1].split("&")[0]
        print(f"Authorization Code: {code}")
        
        print("\n2. Exchanging code for token...")
        token_response = requests.post(
            f"{BASE_URL}/token",
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": "http://localhost:3000/auth-callback",
                "client_id": "test-client",
                "client_secret": "test-secret"
            }
        )
        print(f"Status: {token_response.status_code}")
        print(f"Response: {json.dumps(token_response.json(), indent=2)}")
        
        if token_response.status_code == 200:
            access_token = token_response.json()["access_token"]
            return access_token
    
    return None

def test_mcp_tool_call_with_auth(access_token):
    print("\n=== Testing MCP Tool Call (With Auth) ===")
    
    print("\n1. Testing get_weather tool...")
    payload = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "get_weather",
            "arguments": {
                "city": "London"
            }
        },
        "id": 3
    }
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.post(f"{BASE_URL}/mcp", json=payload, headers=headers)
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    print("\n2. Testing calculate tool...")
    payload = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "calculate",
            "arguments": {
                "expression": "10 + 5 * 2"
            }
        },
        "id": 4
    }
    response = requests.post(f"{BASE_URL}/mcp", json=payload, headers=headers)
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

def test_mcp_tool_call_without_auth():
    print("\n=== Testing MCP Tool Call (Without Auth - Should Fail) ===")
    payload = {
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "get_weather",
            "arguments": {
                "city": "London"
            }
        },
        "id": 5
    }
    response = requests.post(f"{BASE_URL}/mcp", json=payload)
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

if __name__ == "__main__":
    print("=" * 60)
    print("MCP Server Test Suite")
    print("=" * 60)
    
    try:
        test_health()
        test_oauth_metadata()
        test_mcp_initialize()
        test_mcp_tools_list()
        test_mcp_tool_call_without_auth()
        
        access_token = test_oauth_flow()
        if access_token:
            test_mcp_tool_call_with_auth(access_token)
        
        print("\n" + "=" * 60)
        print("All tests completed!")
        print("=" * 60)
        
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Could not connect to server at", BASE_URL)
        print("Make sure the server is running: python main.py")
    except Exception as e:
        print(f"\n❌ Error: {e}")
