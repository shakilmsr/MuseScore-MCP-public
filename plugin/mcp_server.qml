import QtQuick 2.9
import MuseScore 3.0
import FileIO 3.0

MuseScore {
    menuPath: "Plugins.MCP Server"
    description: "Model Context Protocol WebSocket Server"
    version: "1.0"
    requiresScore: false
    pluginType: "dialog"
    width: 350
    height: 150

    FileIO {
        id: tokenFile
        // We will set source in onRun to use the helper method safely
    }

    Rectangle {
        anchors.fill: parent
        color: "#2b2b2b"
        
        Text {
            id: statusText
            anchors.centerIn: parent
            color: "white"
            text: "Starting MCP Server...\nPort: 8084"
            horizontalAlignment: Text.AlignHCenter
        }
    }
    
    onRun: {
        var port = 8084;
        var randomSuffix = Math.floor(Math.random() * 100000000).toString();
        var token = Qt.md5("musescore_mcp_" + randomSuffix);
        
        tokenFile.source = tokenFile.homePath() + "/musescore_mcp_token.txt";
        var writeSuccess = tokenFile.write(token);
        
        console.log("Token written to: " + tokenFile.source + " (Success: " + writeSuccess + ")");
        
        console.log("Starting MCP Server on ws://localhost:" + port);
        console.log("Authentication Token: " + token);
        
        if (typeof api === 'undefined' || typeof api.websocketserver === 'undefined') {
            statusText.text = "ERROR: WebSocket API missing!\nDid you build with MUSESCORE_BUILD_WEBSOCKET=ON?";
            statusText.color = "red";
            console.log("ERROR: api.websocketserver is not available in this build!");
            return;
        }
        
        statusText.text = "MCP Server Listening on ws://localhost:8084\nToken: " + token + "\nWaiting for client...";
        
        api.websocketserver.listen(port, function(clientId) {
            console.log("Client connected: " + clientId);
            statusText.text = "MCP Server Running on ws://localhost:8084\nToken: " + token + "\nClient Connected: " + clientId;
            
            api.websocketserver.onMessage(clientId, function(msg) {
                console.log("Message received from " + clientId + ": " + msg);
                try {
                    var req = JSON.parse(msg);
                    if (req.token !== token) {
                        api.websocketserver.send(clientId, JSON.stringify({ error: "Unauthorized" }));
                        return;
                    }
                    
                    if (req.action === "eval") {
                        var result = eval(req.code);
                        api.websocketserver.send(clientId, JSON.stringify({ id: req.id, result: result }));
                    } else {
                        api.websocketserver.send(clientId, JSON.stringify({ id: req.id, error: "Unknown action" }));
                    }
                } catch (e) {
                    api.websocketserver.send(clientId, JSON.stringify({ error: e.toString() }));
                }
            });
        });
    }
}
