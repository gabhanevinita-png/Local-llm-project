from http.server import BaseHTTPRequestHandler, HTTPServer
import http.client
import json
from datetime import datetime

LOG_FILE = "prompts.jsonl"
OLLAMA_HOST = "127.0.0.1"
OLLAMA_PORT = 11434

class Proxy(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def handle_request(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length else b""

        # Capture prompts sent by Open WebUI
        if self.command == "POST":
            try:
                data = json.loads(body)

                if self.path.startswith("/api/chat"):
                    for message in data.get("messages", []):
                        if message.get("role") == "user":
                            self.log_prompt(
                                data.get("model", "unknown"),
                                message.get("content", "")
                            )

                elif self.path.startswith("/api/generate"):
                    self.log_prompt(
                        data.get("model", "unknown"),
                        data.get("prompt", "")
                    )

                elif self.path.startswith("/v1/chat/completions"):
                    for message in data.get("messages", []):
                        if message.get("role") == "user":
                            self.log_prompt(
                                data.get("model", "unknown"),
                                message.get("content", "")
                            )

            except Exception as e:
                print("Logging error:", e)

        # Forward request to actual Ollama
        try:
            conn = http.client.HTTPConnection(
                OLLAMA_HOST, OLLAMA_PORT, timeout=600
            )

            headers = {
                key: value for key, value in self.headers.items()
                if key.lower() not in (
                    "host", "connection", "content-length",
                    "transfer-encoding"
                )
            }

            headers["Content-Length"] = str(len(body))

            conn.request(
                self.command, self.path,
                body=body, headers=headers
            )

            response = conn.getresponse()

            self.send_response(response.status)

            for key, value in response.getheaders():
                if key.lower() not in (
                    "connection", "transfer-encoding",
                    "content-length"
                ):
                    self.send_header(key, value)

            self.send_header("Connection", "close")
            self.end_headers()

            while True:
                chunk = response.read(8192)
                if not chunk:
                    break
                self.wfile.write(chunk)
                self.wfile.flush()

            conn.close()

        except Exception as e:
            print("Proxy error:", e)
            try:
                self.send_error(502, "Ollama connection failed")
            except Exception:
                pass

    def log_prompt(self, model, prompt):
        if not prompt or not isinstance(prompt, str):
            return

        record = {
            "time": datetime.now().strftime("%H:%M:%S"),
            "model": model,
            "prompt": prompt
        }

        with open(LOG_FILE, "a") as f:
            f.write(json.dumps(record) + "\n")

        print("Prompt captured:", prompt)

    def do_GET(self):
        self.handle_request()

    def do_POST(self):
        self.handle_request()

    def do_DELETE(self):
        self.handle_request()

    def do_OPTIONS(self):
        self.handle_request()

server = HTTPServer(("0.0.0.0", 11435), Proxy)

print("===== OLLAMA MONITORING PROXY =====")
print("Proxy running on port 11435")

server.serve_forever()
