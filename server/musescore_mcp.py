import json
import uuid
import websocket
import os
import tempfile
from fastmcp import FastMCP

# Configuration matching the QML plugin
PORT = 8084
WS_URL = f"ws://localhost:{PORT}"

mcp = FastMCP("MuseScore")

def get_token() -> str:
    """Read the dynamically generated token from the system temp directory."""
    token_path = os.path.join(tempfile.gettempdir(), "musescore_mcp_token.txt")
    if not os.path.exists(token_path):
        return None
    with open(token_path, "r") as f:
        return f.read().strip()

def send_eval(code: str) -> any:
    """Send an eval request to the MuseScore WebSocket plugin and return the parsed response."""
    try:
        ws = websocket.create_connection(WS_URL, timeout=5.0)
    except Exception as e:
        return {"error": f"Failed to connect to MuseScore on {WS_URL}. Is the 'MCP Server' plugin running?"}
    
    token = get_token()
    if not token:
        return {"error": "Token file not found. Please restart the MCP Server plugin in MuseScore."}
        
    req_id = str(uuid.uuid4())
    payload = {
        "id": req_id,
        "token": token,
        "action": "eval",
        "code": code
    }
    
    try:
        ws.send(json.dumps(payload))
        response_str = ws.recv()
        response = json.loads(response_str)
        
        if "error" in response:
            return {"error": f"MuseScore Plugin Error: {response['error']}"}
            
        return response.get("result")
    except Exception as e:
        return {"error": f"Connection lost during execution: {str(e)}"}
    finally:
        ws.close()

@mcp.tool()
def musescore_eval(code: str) -> str:
    """
    Evaluate arbitrary QML/JS code inside the MuseScore plugin environment.
    Use this to interact directly with the 'api' or 'curScore' objects.
    Example: musescore_eval("return curScore.title;")
    """
    result = send_eval(code)
    if result is None:
        return "Success (no return value)"
    if isinstance(result, (dict, list)):
        return json.dumps(result, indent=2)
    return str(result)

@mcp.tool()
def get_score_metadata() -> str:
    """
    Get the metadata for the currently active score in MuseScore (title, composer, number of pages).
    Returns a JSON string or an error if no score is open.
    """
    code = '''
    (function() {
        if (typeof curScore === 'undefined' || !curScore) return { error: "No score is currently open." };
        return {
            title: curScore.title,
            composer: curScore.composer,
            npages: curScore.npages,
            duration: curScore.duration
        };
    })()
    '''
    result = send_eval(code)
    return json.dumps(result, indent=2)

@mcp.tool()
def add_note(pitch: int, duration_denominator: int, staff: int = 0) -> str:
    """
    Adds a musical note to the score on a specific staff.
    duration_denominator: 4 for quarter, 8 for eighth, etc.
    """
    code = f'''
    (function() {{
        if (typeof curScore === 'undefined' || !curScore) return "No score is currently open.";
        curScore.startCmd();
        var cursor = curScore.newCursor();
        cursor.staffIdx = {staff};
        cursor.rewind(0); // 0 = start of score
        cursor.setDuration(1, {duration_denominator});
        cursor.addNote({pitch});
        curScore.endCmd(false);
        return "Note added successfully.";
    }})()
    '''
    return str(send_eval(code))

@mcp.tool()
def export_score(path: str, format: str = "pdf") -> str:
    """
    Exports the currently active score to the disk.
    path: absolute file path to export to (e.g. C:/temp/score.pdf). Use forward slashes!
    format: "pdf", "png", "svg", "mid", "wav", "mp3"
    """
    # Replace backslashes with forward slashes to avoid JSON escaping issues in QML
    path = path.replace('\\\\', '/')
    code = f'''
    (function() {{
        if (typeof curScore === 'undefined' || !curScore) return "No score is currently open.";
        var res = writeScore(curScore, "{path}", "{format}");
        return res ? "Exported successfully to {path}" : "Failed to export score. (Check path permissions or extension)";
    }})()
    '''
    return str(send_eval(code))

@mcp.tool()
def get_score_structure() -> str:
    """
    Returns a structural overview of the score (instruments, tracks, and measure count).
    """
    code = '''
    (function() {
        if (typeof curScore === 'undefined' || !curScore) return { error: "No score is currently open." };
        var parts = [];
        try {
            for (var i = 0; i < curScore.parts.length; i++) {
                var p = curScore.parts[i];
                parts.push({
                    instrumentId: p.instrumentId,
                    partName: p.partName,
                    startTrack: p.startTrack,
                    endTrack: p.endTrack
                });
            }
        } catch(e) {
            // Some nightly builds might have different part APIs
        }
        return {
            nmeasures: curScore.nmeasures,
            ntracks: curScore.ntracks,
            parts: parts
        };
    })()
    '''
    result = send_eval(code)
    return json.dumps(result, indent=2)

@mcp.tool()
def add_text(text: str, text_type: str = "title") -> str:
    """
    Adds structural text to the score.
    text_type: "title", "subtitle", "composer", "lyricist", "partName"
    """
    # Escape quotes
    clean_text = text.replace('"', '\\\\"')
    code = f'''
    (function() {{
        if (typeof curScore === 'undefined' || !curScore) return "No score is currently open.";
        curScore.startCmd();
        curScore.addText("{text_type}", "{clean_text}");
        curScore.endCmd(false);
        return "Added {text_type} successfully.";
    }})()
    '''
    return str(send_eval(code))

if __name__ == "__main__":
    mcp.run(transport="stdio")
