"""
FUNDAMENTALS - A2A and MCP: two protocols, two directions

  MCP  connects an agent to its TOOLS. You call a function and get its result. (chapter 6)
  A2A  connects an agent to ANOTHER AGENT, often from another team or company. You give it a task. It decides itself how
       to do it, may need minutes, and may ask you something back. You never see its tools, prompts or memory.
They are layers, not rivals: an agent reached through A2A can use MCP inside.
Inside ONE application you need neither: agents in the same process can simply share state or call functions.

The parts of A2A (version 1.0):
  AGENT CARD  a public JSON file that says what the agent can do and where: /.well-known/agent-card.json
  MESSAGE     one turn, made of PARTS (text, files, data)
  TASK        the job, with an id and a STATE: submitted, working, input required, completed, failed, ...
  ARTIFACT    the result of a task

Below is a tiny A2A agent with only the Python standard library, so you can see every byte. It covers two operations of
the protocol, without login, streaming or storage. For real work use the official SDK: pip install a2a-sdk

Read first:
  - A2A and MCP: https://a2a-protocol.org/latest/topics/a2a-and-mcp/
  - A2A specification: https://a2a-protocol.org/latest/specification/

Run:  python topics/05_a2a_vs_mcp.py      (starts a server on a free local port, then talks to it)
"""
import json
import re
import threading
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import _common  # noqa: F401

TASKS: dict[str, dict] = {}


# ---------------------------------------------------------------- THE OTHER COMPANY'S AGENT
def agent_card(url: str) -> dict:
    return {
        "name": "Parcel Agent", "description": "Tells you where a parcel is.", "version": "1.0.0",
        "supportedInterfaces": [{"url": url, "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}],
        "capabilities": {"streaming": False},
        "defaultInputModes": ["text/plain"], "defaultOutputModes": ["text/plain"],
        "skills": [{"id": "track", "name": "Track a parcel", "description": "Needs a number like P-42.", "tags": ["parcel"]}],
    }


def send_message(message: dict) -> dict:
    """Start a new task, or continue one if the message has a taskId."""
    text = " ".join(p.get("text", "") for p in message["parts"])
    if message.get("taskId"):
        task = TASKS[message["taskId"]]  # an unknown id raises KeyError, and the caller gets an error
    else:
        task = {"id": str(uuid.uuid4()), "contextId": message.get("contextId") or str(uuid.uuid4())}
        TASKS[task["id"]] = task
    number = re.search(r"P-\d+", text)
    if number is None:
        # This is what makes it an agent and not a function: it can ask back, and the task stays open.
        question = {"messageId": str(uuid.uuid4()), "role": "ROLE_AGENT", "parts": [{"text": "Which parcel number?"}]}
        task["status"] = {"state": "TASK_STATE_INPUT_REQUIRED", "message": question}
    else:
        task["status"] = {"state": "TASK_STATE_COMPLETED"}
        task["artifacts"] = [{"artifactId": "1", "name": "status", "parts": [{"text": f"{number[0]} arrives Friday"}]}]
    return {"task": task}


class Handler(BaseHTTPRequestHandler):
    def _json(self, data: dict, status: int = 200) -> None:
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/.well-known/agent-card.json":
            return self._json(agent_card(f"http://127.0.0.1:{self.server.server_port}/"))
        self._json({"error": "not found"}, 404)

    def do_POST(self) -> None:
        call = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        reply = {"jsonrpc": "2.0", "id": call["id"]}
        try:
            if call["method"] == "SendMessage":
                reply["result"] = send_message(call["params"]["message"])
            elif call["method"] == "GetTask":  # for long jobs: ask later how it is going
                reply["result"] = TASKS[call["params"]["id"]]
            else:
                reply["error"] = {"code": -32601, "message": "Method not found"}
        except KeyError:
            reply["error"] = {"code": -32001, "message": "Task not found"}
        self._json(reply)

    def log_message(self, *args) -> None:
        pass  # keep the lesson output clean


# ---------------------------------------------------------------- OUR AGENT, THE CALLER
def call_agent(url: str, method: str, params: dict) -> dict:
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    request = urllib.request.Request(url, body, {"Content-Type": "application/json", "A2A-Version": "1.0"})
    with urllib.request.urlopen(request, timeout=5) as response:
        reply = json.load(response)
    if "error" in reply:
        raise RuntimeError(reply["error"]["message"])
    return reply["result"]


def user_message(text: str, **ids) -> dict:
    return {"message": {"messageId": str(uuid.uuid4()), "role": "ROLE_USER", "parts": [{"text": text}], **ids}}


def start_server() -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)  # port 0 = any free port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


if __name__ == "__main__":
    server = start_server()
    base = f"http://127.0.0.1:{server.server_port}"

    # 1. DISCOVER: read the card. We learn the skills and the address, not how it works inside.
    with urllib.request.urlopen(base + "/.well-known/agent-card.json", timeout=5) as response:
        card = json.load(response)
    url = card["supportedInterfaces"][0]["url"]
    print("card  :", card["name"], "|", card["skills"][0]["name"], "|", card["skills"][0]["description"])

    # 2. DELEGATE: our request is incomplete, so the agent asks back
    task = call_agent(url, "SendMessage", user_message("Where is my parcel?"))["task"]
    print("state :", task["status"]["state"], "|", task["status"]["message"]["parts"][0]["text"])

    # 3. CONTINUE the same task, by sending its id
    task = call_agent(url, "SendMessage", user_message("It is P-42", taskId=task["id"], contextId=task["contextId"]))["task"]
    print("state :", task["status"]["state"], "|", task["artifacts"][0]["parts"][0]["text"])
    print("later :", call_agent(url, "GetTask", {"id": task["id"]})["status"]["state"])
    server.shutdown()

# BREAK IT: send only "It is P-42" in step 3, without taskId and contextId. It works, but as a NEW task: print len(TASKS)
# and you see 2. The first task stays open forever, waiting for an answer.
