import urllib.request
import json
import time
import os

URL = "http://127.0.0.1:11434"
LOG_FILE = "/home/administrator/local-agent/prompts.jsonl"

position = 0
last_status = None
last_models = None

print("===== LOCAL LLM MONITORING AGENT =====")
print("Monitoring Ollama, models and responses...\n")


def check_ollama():

    global last_status, last_models

    try:

        urllib.request.urlopen(
            URL + "/api/tags", timeout=3
        )

        status = "RUNNING"

        response = urllib.request.urlopen(
            URL + "/api/ps", timeout=3
        )

        data = json.loads(response.read())

        models = [
            m["name"] for m in data.get("models", [])
        ]

        if status != last_status:
            print("\nOllama Status:", status)
            last_status = status

        if models != last_models:

            if models:
                print("Currently Running Model:",
                      ", ".join(models))
            else:
                print("Ollama is running, but no model is loaded.")

            last_models = models

    except Exception:

        if last_status != "NOT RUNNING":
            print("\nOllama Status: NOT RUNNING")

        last_status = "NOT RUNNING"
        last_models = None


def read_events():

    global position

    if not os.path.exists(LOG_FILE):
        return

    if os.path.getsize(LOG_FILE) < position:
        position = 0

    with open(LOG_FILE, "r") as f:

        f.seek(position)

        while True:

            line = f.readline()

            if not line:
                break

            position = f.tell()

            try:
                event = json.loads(line)

                if event["event"] == "prompt":

                    print("\n========== NEW PROMPT ==========")
                    print("Time:", event["time"])
                    print("Model:", event["model"])
                    print("Prompt:", event["prompt"])
                    print("================================")

                elif event["event"] == "response":

                    print("\n========== LLM RESPONSE ==========")
                    print("Model:", event["model"])
                    print("Response:")
                    print(event["response"])
                    print("==================================")

            except Exception as e:
                print("Event error:", e)


while True:

    check_ollama()
    read_events()

    time.sleep(1)
