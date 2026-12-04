
from http.server import BaseHTTPRequestHandler, HTTPServer
import json

TOKEN = "abAgent2026Secure"
LOG_FILE = "/home/administrator/local-agent/remote_events.jsonl"

class Receiver(BaseHTTPRequestHandler):

    def do_POST(self):
        if self.path != "/event":
            self.send_error(404)
            return

        if self.headers.get("X-Auth-Token") != TOKEN:
            self.send_error(401)
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length))

            with open(LOG_FILE, "a") as f:
                f.write(json.dumps(data) + "\n")

            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Event received")

            print("\n===== REMOTE LLM EVENT RECEIVED =====")
            print(json.dumps(data, indent=2))

        except Exception as e:
            self.send_error(400, str(e))

server = HTTPServer(("0.0.0.0", 8765), Receiver)

print("REMOTE MONITORING RECEIVER STARTED")
print("Listening on port 8765")

server.serve_forever()
