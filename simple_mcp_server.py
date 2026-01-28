#!/usr/bin/env python3
"""
Simple MCP Server - No Authentication
Works with StreamableHTTP transport
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import json
import uvicorn

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.post("/")
async def mcp_handler_root(request: Request):
    """Handle MCP requests at root (StreamableHTTP transport)"""
    return await handle_mcp(request)

@app.post("/mcp")
async def mcp_handler(request: Request):
    """Handle MCP requests at /mcp endpoint"""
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
                        "name": "Python MCP Server",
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
                                "text": f"🌤️ Weather in {city}: Sunny, 22°C with light breeze"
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
                                    "text": f"🔢 Result: {result}"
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
    print("🚀 Simple Python MCP Server")
    print("=" * 60)
    print(f"Server URL:     http://localhost:8082")
    print(f"MCP Endpoint:   http://localhost:8082/mcp")
    print(f"Health Check:   http://localhost:8082/health")
    print("=" * 60)
    print("Available Tools:")
    print("  🌤️  get_weather  - Get weather for a city")
    print("  🔢 calculate    - Perform calculations")
    print("=" * 60)
    print("Ready to accept connections!")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8082, log_level="info")
