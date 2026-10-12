import os, json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "openai/gpt-oss-20b"


def evaluate_answer(question, answer):
    if not answer.strip():
        return {"score": 0, "feedback": "No answer was given."}

    prompt = f"""Question: {question}
Student answer: {answer}
Score 0-10 for correctness/completeness. Respond ONLY as JSON:
{{"score": <int>, "feedback": "<1-2 sentences>"}}"""

    r = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": prompt}], temperature=0.3)
    raw = r.choices[0].message.content.strip().replace("```json", "").replace("```", "").strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"score": 0, "feedback": f"Could not parse: {raw}"}


def get_improvement_tip(question, answer, score):
    prompt = f"""Question: {question}
Student's answer: {answer}
Score given: {score}/10

The student wants to improve. Give 2-3 short separate points, one point per line,
no numbering or bullets, just plain lines separated by newlines, explaining specifically
what was missing or incorrect and what to add or fix to score higher."""

    r = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": prompt}], temperature=0.3)
    return r.choices[0].message.content.strip()


def answer_doubt(question, doubt):
    prompt = f"""The student is currently working on this viva question: {question}

They have a doubt/query about it: {doubt}

Answer their doubt clearly and helpfully in 2-4 short sentences. Do not give away
the full answer to the viva question itself unless their doubt directly asks for it."""

    r = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": prompt}], temperature=0.4)
    return r.choices[0].message.content.strip()


def general_chat(message):
    prompt = f"""You are a helpful study assistant inside an AI Viva Examiner app.
Answer the student's question clearly and concisely.

Student: {message}"""

    r = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": prompt}], temperature=0.5)
    return r.choices[0].message.content.strip()


def get_correct_answer(question):
    prompt = f"""Question: {question}
Give the correct answer to this viva question as 3-4 short separate points,
one point per line, no numbering or bullets, just plain lines separated by newlines.
Keep each line short and clear, as if explaining to a student who didn't know the answer."""

    r = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": prompt}], temperature=0.3)
    return r.choices[0].message.content.strip()


if __name__ == "__main__":
    print(evaluate_answer(
        "What is the difference between a list and a tuple in Python?",
        "A list can be changed after creation but a tuple cannot be changed."
    ))