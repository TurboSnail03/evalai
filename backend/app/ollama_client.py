import requests
import base64
import time
from app.config import OLLAMA_BASE_URL

def chat(model: str, prompt: str, image_path: str = None, keep_alive: str = "5m") -> str:
    url = f"{OLLAMA_BASE_URL}/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "keep_alive": keep_alive
    }
    if image_path:
        with open(image_path, "rb") as f:
            encoded = base64.b64encode(f.read()).decode("utf-8")
        payload["images"] = [encoded]

    try:
        response = requests.post(url, json=payload, timeout=600)
        response.raise_for_status()
        return response.json().get("response", "").strip()
    except requests.exceptions.Timeout:
        return "ERROR: Model timed out."
    except Exception as e:
        return f"ERROR: {str(e)}"

def embed(text: str) -> list:
    url = f"{OLLAMA_BASE_URL}/api/embeddings"
    payload = {"model": "nomic-embed-text", "prompt": text}
    try:
        response = requests.post(url, json=payload, timeout=60)
        response.raise_for_status()
        return response.json().get("embedding", [])
    except Exception as e:
        return []

def unload_model(model: str):
    """Force unload a model from VRAM and wait for GPU to release memory."""
    try:
        requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={"model": model, "prompt": "", "keep_alive": 0},
            timeout=10
        )
        print(f"[VRAM] Unloaded {model}")
        time.sleep(2)
    except:
        pass