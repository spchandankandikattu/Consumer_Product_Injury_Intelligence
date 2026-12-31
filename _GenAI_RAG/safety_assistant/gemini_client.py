"""Small helper to call Google Gemini. The API key is read from the environment, never from the code."""
import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]


def load_env_file():
    """Read GEMINI_API_KEY and GEMINI_MODEL from the .env file in the project folder, if it exists."""
    env_file = PROJECT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                name, value = line.split("=", 1)
                os.environ.setdefault(name.strip(), value.strip().strip('"'))


def gemini_available():
    """True if an API key was given."""
    load_env_file()
    key = os.environ.get("GEMINI_API_KEY", "")
    return bool(key) and "your" not in key.lower()


def ask_gemini(prompt, json_output=False):
    """Send one prompt to Gemini and return the text answer."""
    if not gemini_available():
        raise RuntimeError("No Gemini API key found. Add GEMINI_API_KEY to the .env file.")
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    settings = types.GenerateContentConfig(
        temperature=0,                       # 0 = the most stable answers
        response_mime_type="application/json" if json_output else "text/plain")
    # the model name can be changed in the .env file when Google releases a new one
    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    answer = client.models.generate_content(model=model, contents=prompt, config=settings)
    return answer.text or ""
