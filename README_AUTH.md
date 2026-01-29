# Authenticated Python MCP Server

This is a Python MCP server with OAuth 2.0 authentication, similar to the TypeScript database server.

## Features

- ✅ OAuth 2.0 authorization code flow
- ✅ JWT token-based authentication
- ✅ HTTP/HTTPS protocol detection for localhost
- ✅ Protected MCP endpoints
- ✅ Weather and Calculator tools

## Setup

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Run the authenticated server:**
```bash
python mcp_server_auth.py
```

The server will start on **port 8083**.

## Server Endpoints

- **MCP Endpoint:** `http://localhost:8083/mcp`
- **Health Check:** `http://localhost:8083/health`
- **OAuth Authorize:** `http://localhost:8083/authorize`
- **OAuth Token:** `http://localhost:8083/token`
- **OAuth Metadata:** `http://localhost:8083/.well-known/oauth-authorization-server`

## Authentication Flow

1. Add server in the web UI: `http://localhost:8083/mcp` with name `python-auth`
2. Server will show as "unauthorized"
3. Click the "Authenticate" button
4. Login with credentials:
   - **Username:** `demo`
   - **Password:** `demo`
5. Server will connect and show as "connected"

## Available Tools

### 🌤️ get_weather
Get weather information for a city.

**Parameters:**
- `city` (string): City name

**Example:**
```json
{
  "name": "get_weather",
  "arguments": {
    "city": "Paris"
  }
}
```

### 🔢 calculate
Perform mathematical calculations.

**Parameters:**
- `expression` (string): Mathematical expression

**Example:**
```json
{
  "name": "calculate",
  "arguments": {
    "expression": "2 + 2 * 3"
  }
}
```

## Comparison with Other Servers

| Server | Port | Authentication | Status |
|--------|------|----------------|--------|
| Database MCP (TypeScript) | 8081 | ✅ OAuth 2.0 | Requires auth |
| Python MCP (No Auth) | 8082 | ❌ None | Open access |
| Python MCP (Auth) | 8083 | ✅ OAuth 2.0 | Requires auth |

## Configuration

The server uses the following configuration:

- **JWT Secret:** `python-mcp-secret-key-change-in-production`
- **Token Expiry:** 24 hours
- **Default User:** demo/demo

## Security Notes

⚠️ **For Development Only**

This server is configured for development and testing. For production use:

1. Change the JWT secret to a secure random value
2. Implement proper user authentication (database, LDAP, etc.)
3. Use HTTPS in production
4. Add rate limiting
5. Implement proper session management
6. Add logging and monitoring

## Testing

You can test the server with curl:

```bash
# Health check
curl http://localhost:8083/health

# Try to list tools without auth (should fail with 401)
curl -X POST http://localhost:8083/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'

# Get OAuth metadata
curl http://localhost:8083/.well-known/oauth-authorization-server
```

## Troubleshooting

### Server won't start
- Check if port 8083 is already in use
- Ensure all dependencies are installed: `pip install -r requirements.txt`

### Authentication fails
- Check that you're using the correct credentials (demo/demo)
- Verify the OAuth redirect URI matches your web app port (3001)
- Check server logs for detailed error messages

### Token expired
- Tokens expire after 24 hours
- Click "Authenticate" again to get a new token
- Server will automatically reconnect with the new token
