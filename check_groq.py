import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("GROQ_API_KEY")
print("Loaded key (first 10 chars):", key[:10] if key else "NONE FOUND")
print("Key length:", len(key) if key else 0)

if not key:
    print("ERROR: GROQ_API_KEY not found in .env file.")
else:
    client = Groq(api_key=key)
    try:
        models = client.models.list()
        print("\nModels available to your key:")
        for m in models.data:
            print(" -", m.id)
    except Exception as e:
        print("\nERROR calling Groq API:", e)