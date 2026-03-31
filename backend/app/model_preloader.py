import requests
import threading
from app.config import OLLAMA_BASE_URL

MODELS_TO_PRELOAD = [
    "nomic-embed-text",
    "granite3-guardian:2b",
    "deepseek-r1-local",
    "llama3.1:8b",
    "minicpm-v:latest",
]

def ping_model(model: str):
    try:
        requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={"model": model, "prompt": "hi", "stream": False, "keep_alive": "10m"},
            timeout=300
        )
        print(f"[preloader] {model} warmed up")
    except Exception as e:
        print(f"[preloader] {model} failed: {e}")

def preload_models():
    print("[preloader] Warming up models in background...")
    threads = []
    # Preload small models in parallel, large ones sequentially
    small = ["nomic-embed-text", "granite3-guardian:2b"]
    large = ["deepseek-r1-local", "llama3.1:8b", "minicpm-v:latest"]

    for model in small:
        t = threading.Thread(target=ping_model, args=(model,), daemon=True)
        t.start()
        threads.append(t)

    # Large models sequentially to avoid VRAM collision
    for model in large:
        ping_model(model)