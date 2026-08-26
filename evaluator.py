import os, json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "llama-3.3-70b-versatile"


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


def get_correct_answer(question):
    prompt = f"""Question: {question}
Give the correct answer to this viva question as 3-4 short separate points,
one point per line, no numbering or bullets, just plain lines separated by newlines.
Keep each line short and clear, as if explaining to a student who didn't know the answer."""

    r = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": prompt}], temperature=0.3)
    return r.choices[0].message.content.strip()


def answer_doubt(question, message):
    prompt = f"""You are a helpful tutor assisting a student during a viva exam.
The student is currently being asked this viva question: {question}
The student's doubt is: {message}

Give a short, clear explanation to help clear their doubt (3-4 sentences max, plain text, no markdown).
Guide their understanding of the underlying concept. Do not simply state the final answer to
the viva question itself if the student is obviously just asking you to answer it for them —
in that case, nudge them toward reasoning it out instead."""

    r = client.chat.completions.create(model=MODEL, messages=[{"role": "user", "content": prompt}], temperature=0.4)
    return r.choices[0].message.content.strip()


def general_chat(message, conversation_history=None):
    system_context = ("You are a friendly assistant inside an AI Viva Examiner app. "
                       "You can chat normally about anything, and you can also help the student "
                       "decide on or refine a good topic/difficulty/grade-level before they start "
                       "their oral exam (viva). Keep replies concise (2-4 sentences), plain text, no markdown.")
    messages = [{"role": "system", "content": system_context}]
    if conversation_history:
        messages.extend(conversation_history)
    messages.append({"role": "user", "content": message})

    r = client.chat.completions.create(model=MODEL, messages=messages, temperature=0.6)
    return r.choices[0].message.content.strip()


if __name__ == "__main__":
    print(evaluate_answer(
        "What is the difference between a list and a tuple in Python?",
        "A list can be changed after creation but a tuple cannot be changed."
    ))