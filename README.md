# Simple Python MCP Server

A minimal Model Context Protocol (MCP) server implementation in Python.

## Features

- ✅ Simple, no authentication required
- ✅ Works with StreamableHTTP transport
- ✅ Two example tools: `get_weather` and `calculate`
- ✅ Easy to extend with more tools

## Installation

```bash
pip install -r requirements.txt
```

## Usage

Start the server:

```bash
python simple_mcp_server.py
```

The server will run on `http://localhost:8082`

## Add to Your Client

Add this MCP server URL to your client:

```
http://localhost:8082/mcp
```

## Available Tools

### get_weather
Get weather information for a city.

**Parameters:**
- `city` (string, required): City name

**Example:**
```json
{
  "city": "London"
}
```

### calculate
Perform mathematical calculations.

**Parameters:**
- `expression` (string, required): Mathematical expression

**Example:**
```json
{
  "expression": "2 + 2 * 3"
}
```

## Endpoints

- `GET /health` - Health check
- `POST /` - MCP handler (StreamableHTTP)
- `POST /mcp` - MCP handler (alternative)

## Adding New Tools

Edit `simple_mcp_server.py` and add your tool to the `tools/list` response and implement the handler in the `tools/call` section.
