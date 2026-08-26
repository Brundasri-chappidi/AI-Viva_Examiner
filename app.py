import os
import re
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from markupsafe import Markup, escape
from werkzeug.utils import secure_filename
from questions import get_questions_from_topic, get_questions_from_document
from evaluator import evaluate_answer, get_correct_answer, get_improvement_tip, answer_doubt, general_chat

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-this"
os.makedirs("uploads", exist_ok=True)


def format_answer_html(text):
    """Break a raw answer string into one line per typed line (or per sentence), safely escaped."""
    if not text or not text.strip():
        return Markup("(no answer given)")
    text = text.strip()
    if "\n" in text:
        lines = [line.strip() for line in text.split("\n") if line.strip()]
    else:
        lines = re.findall(r'[^.!?]+[.!?]*', text)
        lines = [s.strip() for s in lines if s.strip()]
        if not lines:
            lines = [text]
    escaped_lines = [str(escape(line)) for line in lines]
    return Markup("<br>".join(escaped_lines))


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


@app.route("/api/improve", methods=["POST"])
def api_improve():
    history = session.get("history", [])
    if not history:
        return jsonify({"error": "No answer to improve"}), 400

    last = history[-1]
    tip = get_improvement_tip(last["question"], last["answer"], last["score"])
    return jsonify({"tip": tip})


@app.route("/api/chat", methods=["POST"])
def api_chat():
    message = request.get_json().get("message", "").strip()
    questions = session.get("questions", [])
    i = session.get("current_index", 0)

    if not message:
        return jsonify({"error": "No message provided"}), 400
    if i >= len(questions):
        return jsonify({"error": "No active question"}), 400

    reply = answer_doubt(questions[i], message)
    return jsonify({"reply": reply})


@app.route("/api/general_chat", methods=["POST"])
def api_general_chat():
    message = request.get_json().get("message", "").strip()
    if not message:
        return jsonify({"error": "No message provided"}), 400

    chat_history = session.get("chat_history", [])
    reply = general_chat(message, chat_history)

    chat_history.append({"role": "user", "content": message})
    chat_history.append({"role": "assistant", "content": reply})
    session["chat_history"] = chat_history[-10:]  # keep last 5 exchanges

    return jsonify({"reply": reply})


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
    display_history = []
    for item in history:
        item_copy = dict(item)
        item_copy["answer_html"] = format_answer_html(item.get("answer", ""))
        display_history.append(item_copy)

    return render_template("result.html", history=display_history,
                            total_score=session.get("total_score", 0),
                            max_score=session.get("max_score", 0))


@app.route("/restart")
def restart():
    session.clear()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True, port=5000)