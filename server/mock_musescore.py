import asyncio
import websockets
import json
import os
import tempfile
import uuid

# Store the active token for validation
ACTIVE_TOKEN = ""

async def mock_handler(websocket):
    try:
        async for message in websocket:
            req = json.loads(message)
            print(f"Mock received: {req}")
            
            if req.get("token") != ACTIVE_TOKEN:
                await websocket.send(json.dumps({"error": "Unauthorized"}))
                continue
                
            code = req.get("code", "")
            
            # Simple mock evaluation logic
            if "writeScore" in code:
                res = "Exported successfully to " + code.split('writeScore(curScore, "')[1].split('",')[0]
                await websocket.send(json.dumps({"id": req["id"], "result": res}))
            elif "curScore.parts.length" in code:
                mock_struct = {
                    "nmeasures": 32,
                    "ntracks": 4,
                    "parts": [{"instrumentId": "piano", "partName": "Piano", "startTrack": 0, "endTrack": 1}]
                }
                await websocket.send(json.dumps({"id": req["id"], "result": mock_struct}))
            elif "addNote" in code:
                await websocket.send(json.dumps({"id": req["id"], "result": "Note added successfully."}))
            elif "addText" in code:
                await websocket.send(json.dumps({"id": req["id"], "result": "Added title successfully."}))
            else:
                await websocket.send(json.dumps({"id": req["id"], "result": "Mock success"}))
    except Exception as e:
        print(f"Mock error: {e}")

async def main():
    global ACTIVE_TOKEN
    # Generate dynamic token
    ACTIVE_TOKEN = "mock-dynamic-" + str(uuid.uuid4())
    token_path = os.path.join(tempfile.gettempdir(), "musescore_mcp_token.txt")
    
    with open(token_path, "w") as f:
        f.write(ACTIVE_TOKEN)
        
    print(f"Starting mock MuseScore server on port 8084 with token {ACTIVE_TOKEN} written to {token_path}")
    async with websockets.serve(mock_handler, "localhost", 8084):
        await asyncio.Future()  # run forever

if __name__ == "__main__":
    asyncio.run(main())
