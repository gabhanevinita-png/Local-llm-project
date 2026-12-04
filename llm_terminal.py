import urllib.request
import json
from datetime import datetime

URL = "http://localhost:11434"
MODEL = "deepseek-r1:1.5b"

LOG_FILE = "prompts.jsonl"

def ask_llm():
    print("===== LOCAL DEEPSEEK LLM =====")
    print("Model:", MODEL)

    while True:
        prompt = input("\nYou: ")

        if prompt.lower() == "exit":
            break

        if not prompt.strip():
            continue

        # Share prompt with monitoring agent
        record = {
            "time": datetime.now().strftime("%H:%M:%S"),
            "model": MODEL,
            "prompt": prompt
        }

        with open(LOG_FILE, "a") as f:
            f.write(json.dumps(record) + "\n")

        data = json.dumps({
            "model": MODEL,
            "prompt": prompt,
            "stream": False
        }).encode()

        request = urllib.request.Request(
            URL + "/api/generate",
            data=data,
            headers={"Content-Type": "application/json"}
        )

        try:
            response = urllib.request.urlopen(
                request, timeout=300
            )
            result = json.loads(response.read())

            print("\nDeepSeek:", result["response"])

        except Exception as e:
            print("LLM Error:", e)


ask_llm()
