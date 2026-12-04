import urllib.request
import json
import time
import os

URL = "http://localhost:11434"
LOG_FILE = "prompts.jsonl"

seen = 0
last_status = None
last_models = None

print("===== LOCAL LLM MONITORING AGENT =====")
print("Monitoring Ollama and prompts...\n")

while True:
    try:
        # Check Ollama server
        urllib.request.urlopen(URL + "/api/tags", timeout=3)

        status = "RUNNING"

        # Find currently loaded models
        response = urllib.request.urlopen(
            URL + "/api/ps", timeout=3
        )
        data = json.loads(response.read())

        models = [
            m["name"] for m in data.get("models", [])
        ]

        if status != last_status:
            print("Ollama Status:", status)
            last_status = status

        if models != last_models:
            if models:
                print("Currently Running Model:", ", ".join(models))
            else:
                print("Ollama is running, but no model is loaded.")

            last_models = models

    except Exception:
        if last_status != "NOT RUNNING":
            print("Ollama Status: NOT RUNNING")

        last_status = "NOT RUNNING"
        last_models = None

    # Read new prompts from Terminal 1
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, "r") as f:
            lines = f.readlines()

        while seen < len(lines):
            record = json.loads(lines[seen])

            print("\n========== NEW PROMPT ==========")
            print("Time:", record["time"])
            print("Model:", record["model"])
            print("Prompt:", record["prompt"])
            print("================================")

            seen += 1

    time.sleep(1)
