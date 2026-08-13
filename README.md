# MuseScore MCP Server

This project implements a Model Context Protocol (MCP) server for MuseScore Studio. It allows LLMs (like Claude, acting via Cursor, Cowork, or the Claude Desktop App) to programmatically interact with MuseScore in real-time.

## Features

- **Two-Way Communication**: Read score metadata and write changes directly to a live, open MuseScore window.
- **Dynamic Security Token**: Secure localhost-only connection. The QML plugin dynamically generates an MD5 token every time it starts and passes it to the Python client via the system Temp directory, preventing unauthorized access from rogue local applications.
- **Connection Resiliency**: Auto-reconnects per-tool invocation and traps all WebSocket errors. If MuseScore is closed, the tools return a clear string prompt instructing the LLM to ask the user to open MuseScore, rather than crashing the Python process.
- **High-Level Agent Tools**: Native `fastmcp` tools like `add_note`, `export_score`, `add_text`, and `get_score_structure` prevent the LLM from having to hallucinate QML/JS APIs.

## Architecture

The bridge consists of two main parts:

1. **QML Plugin (`plugin/mcp_server.qml`)**:
   Runs inside MuseScore Studio. It spins up a local WebSocket server (port 8084) using MuseScore's internal network API. It listens for authenticated JavaScript/QML code and evaluates it within the MuseScore application context, giving the agent full control over `curScore` and `api.elements`.

2. **Python MCP Server (`server/musescore_mcp.py`)**:
   A lightweight `fastmcp` Python server that exposes high-level tools to your LLM agent. It translates these tool calls into raw QML eval statements, sends them over WebSocket to the plugin, and returns the serialized result back to the agent.

## Requirements

- **Python 3.12+**
- **uv** (for Python package management)
- **MuseScore Studio 5 Nightly** (The WebSocket API is not compiled into standard stable builds of MuseScore 4. You must use a nightly build of MuseScore 5, which has `MUSESCORE_BUILD_WEBSOCKET=ON` by default).

## Installation & Setup

1. **Install the Plugin**:
   Copy `plugin/mcp_server.qml` into your MuseScore's `plugins` directory.
   Open MuseScore, go to **Plugins > Plugin Manager**, enable **MCP Server**, and click OK.

2. **Start the Bridge**:
   In MuseScore, go to **Plugins > MCP Server**. You will see a dark status window confirming the server is listening on `ws://localhost:8084` with its authentication token.

3. **Run the MCP Server**:
   ```bash
   cd server
   uv sync
   uv run python musescore_mcp.py
   ```

## Available MCP Tools

- `get_score_metadata()`: Get title, composer, duration, and page counts of the current score.
- `get_score_structure()`: Get measure count, tracks, and a list of all instruments/parts.
- `add_note(pitch, duration_denominator, staff)`: Drop a musical note onto a specific staff.
- `add_text(text, text_type)`: Add structural text (title, composer, subtitle, etc).
- `export_score(path, format)`: Trigger a background export to PDF, PNG, WAV, MP3, MIDI, etc.
- `musescore_eval(code)`: The lowest level tool. Evaluate arbitrary QML/JS directly against the MuseScore object model.

## Adding to Claude Desktop

Add the following to your `claude_desktop_config.json`:

```json
"mcpServers": {
  "musescore": {
    "command": "uv",
    "args": ["run", "python", "musescore_mcp.py"],
    "cwd": "C:\\Users\\shaki\\DevProjects\\MuseScore-MCP\\server"
  }
}
```
