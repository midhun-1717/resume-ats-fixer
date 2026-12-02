import tomllib
from google import genai
from google.genai import types

key = tomllib.load(open(".streamlit/secrets.toml", "rb"))["GEMINI_API_KEY"]
client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=20000))

names = []
for m in client.models.list():
    actions = getattr(m, "supported_actions", None) or []
    if "flash" in m.name and "generateContent" in actions:
        names.append(m.name)

print("Flash models on your key:", len(names))
for n in names[:8]:
    try:
        r = client.models.generate_content(model=n, contents="Reply with one word: hi")
        print("OK  ", n, "->", (r.text or "").strip()[:20])
    except Exception as e:
        print("FAIL", n, "->", str(e)[:60])