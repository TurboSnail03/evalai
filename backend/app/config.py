from dotenv import load_dotenv
import os

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
HTR_MODEL = os.getenv("HTR_MODEL", "richardyoung/olmocr2:7b-q8")
VISION_MODEL = os.getenv("VISION_MODEL", "minicpm-v:latest")
REASONING_MODEL = os.getenv("REASONING_MODEL", "deepseek-r1-local")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")
FACTCHECK_MODEL = os.getenv("FACTCHECK_MODEL", "granite3-guardian:2b")
FEEDBACK_MODEL = os.getenv("FEEDBACK_MODEL", "llama3.1:8b")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "outputs")