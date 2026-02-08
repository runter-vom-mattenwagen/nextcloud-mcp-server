#!/usr/bin/env python3
"""
Nextcloud MCP Server for Claude Desktop
Provides Nextcloud WebDAV access as MCP tools
"""

import json
import sys
import subprocess
from pathlib import Path

NEXTCLOUD_CLIENT = Path(__file__).parent / "nextcloud_client.py"


def send_response(response):
    """Send JSON-RPC response via stdout"""
    print(json.dumps(response), flush=True)


def handle_initialize(request):
    """Initialize handshake"""
    send_response({
        "jsonrpc": "2.0",
        "id": request.get("id"),
        "result": {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "tools": {}
            },
            "serverInfo": {
                "name": "nextcloud",
                "version": "1.0.0"
            }
        }
    })


def handle_tools_list(request):
    """Return available tools"""
    tools = [
        {
            "name": "nextcloud_list",
            "description": "List files and directories in Nextcloud",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Remote path to list (default: root)",
                        "default": "/"
                    }
                }
            }
        },
        {
            "name": "nextcloud_download",
            "description": "Download a file from Nextcloud to local filesystem",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "remote_path": {
                        "type": "string",
                        "description": "Remote file path in Nextcloud"
                    },
                    "local_path": {
                        "type": "string",
                        "description": "Local destination path (optional, defaults to filename in current dir)"
                    }
                },
                "required": ["remote_path"]
            }
        },
        {
            "name": "nextcloud_upload",
            "description": "Upload a file from local filesystem to Nextcloud. If remote_path is a directory (or ends with /), the file will be uploaded there with its original name.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "local_path": {
                        "type": "string",
                        "description": "Local file path to upload"
                    },
                    "remote_path": {
                        "type": "string",
                        "description": "Remote destination (file path or directory, e.g. 'Claude/' to upload to Claude folder)"
                    }
                },
                "required": ["local_path"]
            }
        },
        {
            "name": "nextcloud_mkdir",
            "description": "Create a directory in Nextcloud",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Remote directory path to create"
                    }
                },
                "required": ["path"]
            }
        },
        {
            "name": "nextcloud_delete",
            "description": "Delete a file or directory in Nextcloud",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Remote path to delete"
                    }
                },
                "required": ["path"]
            }
        },
        {
            "name": "nextcloud_cat",
            "description": "Read and display content of a text file in Nextcloud",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Remote file path to read"
                    }
                },
                "required": ["path"]
            }
        }
    ]
    
    send_response({
        "jsonrpc": "2.0",
        "id": request.get("id"),
        "result": {
            "tools": tools
        }
    })


def handle_tools_call(request):
    """Execute tool"""
    params = request.get("params", {})
    tool_name = params.get("name")
    arguments = params.get("arguments", {})
    
    # Map tool name to nextcloud_client.py command
    command_map = {
        "nextcloud_list": ["list"],
        "nextcloud_download": ["download"],
        "nextcloud_upload": ["upload"],
        "nextcloud_mkdir": ["mkdir"],
        "nextcloud_delete": ["delete"],
        "nextcloud_cat": ["cat"]
    }
    
    if tool_name not in command_map:
        send_response({
            "jsonrpc": "2.0",
            "id": request.get("id"),
            "error": {
                "code": -32601,
                "message": f"Unknown tool: {tool_name}"
            }
        })
        return
    
    # Build command
    cmd = ["python3", str(NEXTCLOUD_CLIENT)] + command_map[tool_name]
    
    # Add arguments
    if tool_name == "nextcloud_list":
        cmd.append(arguments.get("path", "/"))
    elif tool_name == "nextcloud_download":
        cmd.append(arguments["remote_path"])
        if "local_path" in arguments:
            cmd.append(arguments["local_path"])
    elif tool_name == "nextcloud_upload":
        cmd.append(arguments["local_path"])
        if "remote_path" in arguments:
            cmd.append(arguments["remote_path"])
    elif tool_name in ["nextcloud_mkdir", "nextcloud_delete", "nextcloud_cat"]:
        cmd.append(arguments["path"])
    
    # Execute
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            send_response({
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": result.stdout
                        }
                    ]
                }
            })
        else:
            send_response({
                "jsonrpc": "2.0",
                "id": request.get("id"),
                "error": {
                    "code": -32000,
                    "message": f"Command failed: {result.stderr}"
                }
            })
    except subprocess.TimeoutExpired:
        send_response({
            "jsonrpc": "2.0",
            "id": request.get("id"),
            "error": {
                "code": -32000,
                "message": "Command timeout"
            }
        })
    except Exception as e:
        send_response({
            "jsonrpc": "2.0",
            "id": request.get("id"),
            "error": {
                "code": -32000,
                "message": str(e)
            }
        })


def main():
    """Main loop - reads JSON-RPC from stdin"""
    for line in sys.stdin:
        try:
            request = json.loads(line)
            method = request.get("method")
            
            if method == "initialize":
                handle_initialize(request)
            elif method == "notifications/initialized":
                # Client confirms initialization - no response needed
                continue
            elif method == "tools/list":
                handle_tools_list(request)
            elif method == "tools/call":
                handle_tools_call(request)
            else:
                # Only send error if there's an ID (request, not notification)
                if request.get("id") is not None:
                    send_response({
                        "jsonrpc": "2.0",
                        "id": request.get("id"),
                        "error": {
                            "code": -32601,
                            "message": f"Method not found: {method}"
                        }
                    })
        except json.JSONDecodeError:
            continue
        except Exception:
            continue


if __name__ == "__main__":
    main()
