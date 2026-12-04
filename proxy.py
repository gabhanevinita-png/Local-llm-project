import os 
from http.server import BaseHTTPRequestHandler, HTTPServer
import http.client
import json
import uuid
from datetime import datetime

LOG_FILE = "/home/administrator/local-agent/prompts.jsonl"
OLLAMA_HOST = "127.0.0.1"
OLLAMA_PORT = 11434


def log_event(event):
    event["time"] = datetime.now().strftime("%H:%M:%S")

    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(event) + "\n")


def get_text(content):
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        return " ".join(
            item.get("text", "")
            for item in content
            if isinstance(item, dict)
        )

    return ""


def get_prompt(data, path):
    if path.startswith("/api/generate"):
        return data.get("prompt", "")

    messages = data.get("messages", [])

    for message in reversed(messages):
        if message.get("role") == "user":
            return get_text(message.get("content", ""))

    return ""


class Proxy(BaseHTTPRequestHandler):

    protocol_version = "HTTP/1.0"

    def handle_request(self):
        print("REQUEST RECEIVED:", self.command, self.path, flush=True)

        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length else b""

        request_id = str(uuid.uuid4())
        model = "unknown"
        prompt = ""

        # Capture incoming prompt
        if self.command == "POST":

            try:
                data = json.loads(body)

                model = data.get("model", "unknown")

                if (
                    self.path.startswith("/api/chat")
                    or self.path.startswith("/api/generate")
                    or self.path.startswith("/v1/chat/completions")
                ):

                    prompt = get_prompt(data, self.path)

                if prompt:
                    log_event({
                        "event": "prompt",
                        "id": request_id,
                        "model": model,
                        "prompt": prompt
                    })

                    print("\nNEW PROMPT:", prompt)

            except Exception as e:
                print("Prompt logging error:", e)

        # Forward request to Ollama
        try:

            conn = http.client.HTTPConnection(
                OLLAMA_HOST,
                OLLAMA_PORT,
                timeout=600
            )

            headers = {
                key: value
                for key, value in self.headers.items()
                if key.lower() not in (
                    "host",
                    "connection",
                    "content-length",
                    "transfer-encoding",
                    "accept-encoding"
                )
            }

            headers["Accept-Encoding"] = "identity"

            if body:
                headers["Content-Length"] = str(len(body))

            conn.request(
                self.command,
                self.path,
                body=body if body else None,
                headers=headers
            )

            upstream = conn.getresponse()

            self.send_response(upstream.status)

            for key, value in upstream.getheaders():

                if key.lower() not in (
                    "connection",
                    "transfer-encoding",
                    "content-length"
                ):
                    self.send_header(key, value)

            self.send_header("Connection", "close")
            self.end_headers()

            # Capture and forward response simultaneously
            response_text = ""
            buffer = b""

            def process_line(line):

                nonlocal response_text

                line = line.strip()

                if not line:
                    return

                if line.startswith(b"data:"):
                    line = line[5:].strip()

                if line == b"[DONE]":
                    return

                try:
                    item = json.loads(line)

                    text = ""

                    if "message" in item:
                        text = get_text(
                            item["message"].get("content", "")
                        )

                    elif "response" in item:
                        text = item["response"]

                    elif "choices" in item and item["choices"]:
                        choice = item["choices"][0]

                        delta = choice.get("delta", {})
                        message = choice.get("message", {})

                        text = (
                            delta.get("content")
                            or message.get("content")
                            or ""
                        )

                    if isinstance(text, str):
                        response_text += text

                except (ValueError, TypeError):
                    pass

            while True:

                chunk = upstream.read1(8192)

                if not chunk:
                    break

                # Send original response to Open WebUI
                self.wfile.write(chunk)
                self.wfile.flush()

                buffer += chunk

                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    process_line(line)

            if buffer:
                process_line(buffer)

            # Save final LLM response
            if prompt:

                log_event({
                    "event": "response",
                    "id": request_id,
                    "model": model,
                    "response": response_text,
                    "status": upstream.status
                })

                print("\nLLM RESPONSE CAPTURED")

            conn.close()

        except Exception as e:

            print("Proxy error:", e)

            try:
                self.send_error(502, "Ollama connection failed")
            except Exception:
                pass

    def do_GET(self):
        self.handle_request()

    def do_POST(self):
        self.handle_request()

    def do_DELETE(self):
        self.handle_request()

    def do_OPTIONS(self):
        self.handle_request()

    def do_PUT(self):
        self.handle_request()

    def do_PATCH(self):
        self.handle_request()


server = HTTPServer(("0.0.0.0", 11435), Proxy)

print("===== OLLAMA MONITORING PROXY =====")
print("Proxy running on port 11435")
print("Capturing prompts and LLM responses...")

server.serve_forever()
