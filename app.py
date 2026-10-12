import os
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from werkzeug.utils import secure_filename
from questions import get_questions_from_topic, get_questions_from_document
from evaluator import evaluate_answer, get_correct_answer, get_improvement_tip, answer_doubt, general_chat

import re
from markupsafe import Markup, escape


def format_lines(text):
    """Split text into sentences, one per line, safely escaped for HTML."""
    if not text:
        return text
    parts = re.split(r'(?<=[.!?])\s+', text.strip())
    return Markup("<br>".join(str(escape(p)) for p in parts if p))


app = Flask(__name__)
app.secret_key = "dev-secret-key-change-this"
os.makedirs("uploads", exist_ok=True)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/start", methods=["POST"])
def start():
    num_q = int(request.form.get("num_questions", 5))
    topic = request.form.get("topic", "").strip()
    grade_level = request.form.get("grade_level", "Undergraduate")
    difficulty = request.form.get("difficulty", "Medium")
    file = request.files.get("file")

    if file and file.filename:
        path = os.path.join("uploads", secure_filename(file.filename))
        file.save(path)
        questions = get_questions_from_document(path, num_q, grade_level, difficulty)
    elif topic:
        questions = get_questions_from_topic(topic, num_q, grade_level, difficulty)
    else:
        questions = []

    if not questions:
        return render_template("index.html", error="Could not generate questions. Try again.")

    session.update(questions=questions, current_index=0, total_score=0,
                    max_score=len(questions) * 10, history=[])
    return redirect(url_for("viva"))


@app.route("/viva")
def viva():
    questions = session.get("questions")
    if not questions:
        return redirect(url_for("index"))
    i = session.get("current_index", 0)
    if i >= len(questions):
        return redirect(url_for("result"))
    return render_template("viva.html", question=questions[i], question_number=i + 1, total_questions=len(questions))


@app.route("/api/evaluate", methods=["POST"])
def api_evaluate():
    answer = request.get_json().get("answer", "").strip()
    questions = session.get("questions", [])
    i = session.get("current_index", 0)
    if i >= len(questions):
        return jsonify({"error": "No active question"}), 400

    result = evaluate_answer(questions[i], answer)
    history = session.get("history", [])
    history.append({"question": questions[i], "answer": answer,
                     "score": result.get("score", 0), "feedback": result.get("feedback", "")})
    session["history"] = history
    session["total_score"] = session.get("total_score", 0) + result.get("score", 0)
    return jsonify(result)


@app.route("/api/doubt", methods=["POST"])
def api_doubt():
    data = request.get_json()
    doubt = data.get("doubt", "").strip()
    questions = session.get("questions", [])
    i = session.get("current_index", 0)
    if not doubt or i >= len(questions):
        return jsonify({"error": "Missing doubt or no active question"}), 400

    answer = answer_doubt(questions[i], doubt)
    return jsonify({"answer": answer})


@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json()
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"error": "Message is required"}), 400

    reply = general_chat(message)
    return jsonify({"reply": reply})


@app.route("/api/improve", methods=["POST"])
def api_improve():
    history = session.get("history", [])
    if not history:
        return jsonify({"error": "No answer to improve"}), 400

    last = history[-1]
    tip = get_improvement_tip(last["question"], last["answer"], last["score"])
    return jsonify({"tip": tip})


@app.route("/api/skip", methods=["POST"])
def api_skip():
    questions = session.get("questions", [])
    i = session.get("current_index", 0)
    if i >= len(questions):
        return jsonify({"error": "No active question"}), 400

    question = questions[i]
    correct_answer = get_correct_answer(question)

    history = session.get("history", [])
    history.append({"question": question, "answer": "(skipped)", "score": 0,
                     "feedback": "Skipped. Correct answer: " + correct_answer})
    session["history"] = history

    return jsonify({"score": 0, "feedback": correct_answer})


@app.route("/api/retry", methods=["POST"])
def api_retry():
    history = session.get("history", [])
    if history:
        last = history.pop()
        session["total_score"] = session.get("total_score", 0) - last.get("score", 0)
        session["history"] = history
    return jsonify({"ok": True})


@app.route("/viva/next", methods=["POST"])
def viva_next():
    session["current_index"] = session.get("current_index", 0) + 1
    questions = session.get("questions", [])
    if session["current_index"] >= len(questions):
        return jsonify({"done": True, "redirect": url_for("result")})
    return jsonify({"done": False, "redirect": url_for("viva")})


@app.route("/result")
def result():
    history = session.get("history", [])
    for item in history:
        item["answer_display"] = format_lines(item["answer"]) if item["answer"] != "(skipped)" else item["answer"]

    return render_template("result.html", history=history,
                            total_score=session.get("total_score", 0),
                            max_score=session.get("max_score", 0))


@app.route("/restart")
def restart():
    session.clear()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True, port=5000)