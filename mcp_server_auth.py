#!/usr/bin/env python3
"""
Authenticated Python MCP Server with OAuth 2.0
Port: 8083
"""

from fastapi import FastAPI, Request, HTTPException, Depends, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
import json
import uvicorn
import jwt
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
PORT = 8083
JWT_SECRET = "python-mcp-secret-key-change-in-production"
IS_PROD = False

# OAuth storage
auth_codes = {}  # code -> {redirect_uri, state}

# Public methods that don't require authentication
PUBLIC_METHODS = ["initialize", "notifications/initialized"]

def get_server_url(request: Request) -> str:
    """Get server URL with correct protocol for localhost"""
    host = request.headers.get("host", f"localhost:{PORT}")
    protocol = "http" if "localhost" in host else "https"
    return f"{protocol}://{host}"

def verify_token(request: Request) -> Optional[dict]:
    """Verify JWT token from Authorization header"""
    auth_header = request.headers.get("authorization", "")
    
    if not auth_header.startswith("Bearer "):
        return None
    
    token = auth_header.replace("Bearer ", "")
    
    try:
        # Decode without audience validation (we'll do it manually for flexibility)
        decoded = jwt.decode(token, JWT_SECRET, algorithms=["HS256"], options={"verify_aud": False})
        
        # Validate audience - be flexible with /mcp suffix
        server_url = get_server_url(request)
        expected_audience = f"{server_url}/mcp"
        token_audience = decoded.get("aud", "")
        
        print(f"[AUTH] Validating token...")
        print(f"[AUTH] Request host: {request.headers.get('host')}")
        print(f"[AUTH] Server URL: {server_url}")
        print(f"[AUTH] Expected audience: {expected_audience}")
        print(f"[AUTH] Token audience: {token_audience}")
        
        # Accept if audience matches exactly or if it's the same resource
        if token_audience != expected_audience:
            # Also accept if the audience is for this server (with or without /mcp)
            if not (token_audience == expected_audience or 
                    token_audience.replace("/mcp", "") == server_url or
                    f"{token_audience}/mcp" == expected_audience):
                print(f"[AUTH] Token audience mismatch: expected {expected_audience}, got {token_audience}")
                print(f"[AUTH] Server URL: {server_url}, Token aud: {token_audience}")
                return None
        
        print(f"[AUTH] Token validated successfully for audience: {token_audience}")
        return decoded
    except jwt.InvalidTokenError as e:
        print(f"[AUTH] Invalid token: {e}")
        return None

async def auth_middleware(request: Request):
    """Check authentication for protected endpoints"""
    try:
        body = await request.json()
        method = body.get("method")
        
        # Allow public methods
        if method in PUBLIC_METHODS:
            return
        
        # Check for valid token
        decoded = verify_token(request)
        if not decoded:
            server_url = get_server_url(request)
            raise HTTPException(
                status_code=401,
                detail={
                    "error": "unauthorized",
                    "error_description": "Invalid API Key or Bearer Token"
                },
                headers={
                    "WWW-Authenticate": f'Bearer realm="{server_url}", resource="{server_url}/mcp", authorization_servers="{server_url}"'
                }
            )
    except json.JSONDecodeError:
        pass

@app.get("/health")
async def health():
    return {"status": "healthy"}

# OAuth 2.0 Discovery Endpoints
@app.get("/.well-known/oauth-protected-resource")
async def oauth_protected_resource(request: Request):
    server_url = get_server_url(request)
    return {
        "resource": f"{server_url}/mcp",
        "authorization_servers": [server_url],
        "scopes_supported": ["mcp"],
        "bearer_methods_supported": ["header"]
    }

@app.get("/.well-known/oauth-authorization-server")
async def oauth_authorization_server(request: Request):
    server_url = get_server_url(request)
    return {
        "issuer": server_url,
        "authorization_endpoint": f"{server_url}/authorize",
        "token_endpoint": f"{server_url}/token",
        "registration_endpoint": f"{server_url}/register",
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code"],
        "token_endpoint_auth_methods_supported": ["client_secret_post", "none"],
        "scopes_supported": ["mcp"]
    }

@app.get("/authorize")
async def authorize(
    request: Request,
    client_id: Optional[str] = None,
    response_type: Optional[str] = None,
    redirect_uri: Optional[str] = None,
    state: Optional[str] = None,
    scope: Optional[str] = None,
    resource: Optional[str] = None
):
    server_url = get_server_url(request)
    expected_resource = f"{server_url}/mcp"
    
    # Validate resource parameter
    if resource and resource != expected_resource:
        return JSONResponse(
            status_code=400,
            content={
                "error": "invalid_resource",
                "error_description": "Resource parameter does not match this server"
            }
        )
    
    print(f"[OAUTH] Authorize request: client_id={client_id}, response_type={response_type}, resource={resource or expected_resource}")
    
    # Return login form
    return HTMLResponse(f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Python MCP Server - Login</title>
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                display: flex;
                justify-content: center;
                align-items: center;
                min-height: 100vh;
                margin: 0;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            }}
            .login-container {{
                background: white;
                padding: 2rem;
                border-radius: 12px;
                box-shadow: 0 10px 40px rgba(0,0,0,0.2);
                width: 100%;
                max-width: 400px;
            }}
            h1 {{
                margin: 0 0 1.5rem 0;
                color: #333;
                font-size: 1.5rem;
                text-align: center;
            }}
            .server-info {{
                background: #f8f9fa;
                padding: 1rem;
                border-radius: 8px;
                margin-bottom: 1.5rem;
                font-size: 0.9rem;
                color: #666;
            }}
            .form-group {{
                margin-bottom: 1rem;
            }}
            label {{
                display: block;
                margin-bottom: 0.5rem;
                color: #555;
                font-weight: 500;
            }}
            input {{
                width: 100%;
                padding: 0.75rem;
                border: 1px solid #ddd;
                border-radius: 6px;
                font-size: 1rem;
                box-sizing: border-box;
            }}
            button {{
                width: 100%;
                padding: 0.75rem;
                background: #667eea;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 1rem;
                font-weight: 600;
                cursor: pointer;
                transition: background 0.2s;
            }}
            button:hover {{
                background: #5568d3;
            }}
            .emoji {{
                font-size: 2rem;
                text-align: center;
                margin-bottom: 1rem;
            }}
        </style>
    </head>
    <body>
        <div class="login-container">
            <div class="emoji">🐍</div>
            <h1>Python MCP Server</h1>
            <div class="server-info">
                <strong>Server:</strong> Port {PORT}<br>
                <strong>Tools:</strong> Weather & Calculator
            </div>
            <form method="post" action="/authorize">
                <input type="hidden" name="response_type" value="{response_type or 'code'}">
                <input type="hidden" name="redirect_uri" value="{redirect_uri or ''}">
                <input type="hidden" name="state" value="{state or ''}">
                <div class="form-group">
                    <label for="username">Username</label>
                    <input type="text" id="username" name="username" placeholder="Enter username" required>
                </div>
                <div class="form-group">
                    <label for="password">Password</label>
                    <input type="password" id="password" name="password" placeholder="Enter password" required>
                </div>
                <button type="submit">Authorize Access</button>
            </form>
        </div>
    </body>
    </html>
    """)

@app.post("/authorize")
async def authorize_post(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    response_type: str = Form(...),
    redirect_uri: str = Form(...),
    state: Optional[str] = Form(None)
):
    # Simple authentication (demo purposes)
    if username == "demo" and password == "demo":
        # Generate authorization code
        code = secrets.token_urlsafe(16)
        auth_codes[code] = {
            "redirect_uri": redirect_uri,
            "state": state
        }
        
        print(f"[OAUTH] Login successful, generating code: {code}")
        
        # Redirect back to client with code
        redirect_url = f"{redirect_uri}?code={code}"
        if state:
            redirect_url += f"&state={state}"
        
        return HTMLResponse(f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Authorization Successful</title>
            <meta http-equiv="refresh" content="0;url={redirect_url}">
        </head>
        <body>
            <p>Redirecting...</p>
        </body>
        </html>
        """)
    else:
        return HTMLResponse("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Login Failed</title>
        </head>
        <body>
            <h1>Invalid credentials</h1>
            <p>Please try again.</p>
        </body>
        </html>
        """, status_code=401)

@app.post("/token")
async def token(
    request: Request,
    grant_type: str = Form(...),
    code: str = Form(...),
    redirect_uri: str = Form(...),
    resource: Optional[str] = Form(None)
):
    server_url = get_server_url(request)
    expected_resource = f"{server_url}/mcp"
    
    print(f"[OAUTH] Token request - grant_type: {grant_type}, code: {code}, resource: {resource}")
    
    # Validate resource parameter
    if resource and resource != expected_resource:
        print(f"[OAUTH] Invalid resource parameter in token request: {resource}, expected: {expected_resource}")
        return JSONResponse(
            status_code=400,
            content={
                "error": "invalid_resource",
                "error_description": "Resource parameter does not match this server"
            }
        )
    
    if grant_type == "authorization_code" and code in auth_codes:
        saved = auth_codes.pop(code)
        
        # Generate JWT access token
        now = datetime.now(timezone.utc)
        token_payload = {
            "sub": "mcp-user",
            "role": "user",
            "aud": expected_resource,
            "iss": server_url,
            "iat": now,
            "exp": now + timedelta(hours=24)
        }
        access_token = jwt.encode(token_payload, JWT_SECRET, algorithm="HS256")
        
        print(f"[OAUTH] Token generated successfully")
        print(f"[OAUTH] Token payload: aud={expected_resource}, iss={server_url}")
        
        return {
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": 86400
        }
    
    return JSONResponse(
        status_code=400,
        content={
            "error": "invalid_grant",
            "error_description": "Invalid authorization code"
        }
    )

@app.post("/mcp")
async def mcp_handler(request: Request):
    """Handle MCP requests with authentication"""
    await auth_middleware(request)
    return await handle_mcp(request)

async def handle_mcp(request: Request):
    """Process MCP JSON-RPC requests"""
    try:
        body = await request.json()
        method = body.get("method")
        request_id = body.get("id")
        params = body.get("params", {})
        
        print(f"[MCP] {method}")
        
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "tools": {},
                        "resources": {},
                        "prompts": {}
                    },
                    "serverInfo": {
                        "name": "Python MCP Server (Authenticated)",
                        "version": "1.0.0"
                    }
                }
            }
        
        elif method == "notifications/initialized":
            print(f"[MCP] Client initialized")
            return {"status": "ok"}
        
        elif method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "tools": [
                        {
                            "name": "get_weather",
                            "description": "Get weather information for a city",
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "city": {
                                        "type": "string",
                                        "description": "City name"
                                    }
                                },
                                "required": ["city"]
                            }
                        },
                        {
                            "name": "calculate",
                            "description": "Perform a mathematical calculation",
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "expression": {
                                        "type": "string",
                                        "description": "Mathematical expression to evaluate"
                                    }
                                },
                                "required": ["expression"]
                            }
                        }
                    ]
                }
            }
        
        elif method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            
            if tool_name == "get_weather":
                city = arguments.get("city", "Unknown")
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": f"🌤️ Weather in {city}: Sunny, 22°C with light breeze (Authenticated Python Server)"
                            }
                        ]
                    }
                }
            
            elif tool_name == "calculate":
                expression = arguments.get("expression", "0")
                try:
                    # Safe eval with limited scope
                    result = eval(expression, {"__builtins__": {}}, {})
                    return {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "result": {
                            "content": [
                                {
                                    "type": "text",
                                    "text": f"🔢 Result: {result} (Authenticated Python Server)"
                                }
                            ]
                        }
                    }
                except Exception as e:
                    return {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "error": {
                            "code": -32000,
                            "message": f"Calculation error: {str(e)}"
                        }
                    }
            
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32601,
                    "message": f"Unknown tool: {tool_name}"
                }
            }
        
        elif method == "resources/list":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {"resources": []}
            }
        
        elif method == "prompts/list":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {"prompts": []}
            }
        
        else:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32601,
                    "message": f"Method not found: {method}"
                }
            }
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"[MCP] Error: {e}")
        return {
            "jsonrpc": "2.0",
            "id": None,
            "error": {
                "code": -32700,
                "message": f"Parse error: {str(e)}"
            }
        }

if __name__ == "__main__":
    print("=" * 60)
    print("🐍 Authenticated Python MCP Server with OAuth 2.0")
    print("=" * 60)
    print(f"Server URL:     http://localhost:{PORT}")
    print(f"MCP Endpoint:   http://localhost:{PORT}/mcp")
    print(f"Health Check:   http://localhost:{PORT}/health")
    print(f"OAuth Authorize: http://localhost:{PORT}/authorize")
    print(f"OAuth Token:    http://localhost:{PORT}/token")
    print("=" * 60)
    print("Available Tools:")
    print("  🌤️  get_weather  - Get weather for a city")
    print("  🔢 calculate    - Perform calculations")
    print("=" * 60)
    print("Authentication: OAuth 2.0 (Username: demo, Password: demo)")
    print("=" * 60)
    print("Ready to accept connections!")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="info")
