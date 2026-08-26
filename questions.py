import os, json
from groq import Groq
from dotenv import load_dotenv
from pypdf import PdfReader
from PIL import Image
import pytesseract

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.3-70b-versatile"
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def _ask_llm(context, n=5, grade="Undergraduate", difficulty="Medium"):
    prompt = f"""Create {n} viva questions for a {grade} student at {difficulty} difficulty.
Content: {context}
Respond ONLY as a JSON list of strings, e.g. ["Q1?", "Q2?"]"""

    r = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": prompt}], temperature=0.5)
    raw = r.choices[0].message.content.strip().replace("```json", "").replace("```", "").strip()

    try:
        q = json.loads(raw)
        return q if isinstance(q, list) else []
    except json.JSONDecodeError:
        print("Could not parse:", raw)
        return []


def get_questions_from_topic(topic, n=5, grade="Undergraduate", difficulty="Medium"):
    return _ask_llm(f"Topic: {topic}", n, grade, difficulty)


def get_questions_from_document(path, n=5, grade="Undergraduate", difficulty="Medium"):
    if not os.path.exists(path):
        return []
    ext = os.path.splitext(path)[1].lower()

    try:
        if ext == ".txt":
            content = open(path, encoding="utf-8").read()
        elif ext == ".pdf":
            content = "".join(p.extract_text() or "" for p in PdfReader(path).pages)
        elif ext in (".jpg", ".jpeg", ".png"):
            content = pytesseract.image_to_string(Image.open(path))
        else:
            return []
    except Exception as e:
        print("Extraction error:", e)
        return []

    content = content.strip()[:8000]
    return _ask_llm(content, n, grade, difficulty) if content else []


if __name__ == "__main__":
    for q in get_questions_from_topic("Python basics", 3):
        print("-", q)