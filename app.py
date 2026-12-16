
from flask import Flask, render_template, request, jsonify
from datetime import date, timedelta

import database

app = Flask(__name__)

database.initialize_database()


# HOME DASHBOARD
@app.route("/")
def home():
    stats = database.get_dashboard()
    return render_template("index.html", stats=stats)


# TOPICS PAGE
@app.route("/topics")
def topics():
    all_topics = database.get_topics()
    return render_template("topics.html", topics=all_topics)


# ADD TOPIC
@app.route("/api/topics", methods=["POST"])
def add_topic():
    data = request.get_json(silent=True) or {}

    title = str(data.get("title", "")).strip()
    notes = str(data.get("notes", "")).strip()
    question = str(data.get("question", "")).strip()
    answer = str(data.get("answer", "")).strip()

    if not title:
        return jsonify({"error": "Topic title is required."}), 400

    if not question or not answer:
        return jsonify({"error": "Question and answer are required."}), 400

    database.add_topic(title, notes, question, answer)

    return jsonify({"message": "Topic added successfully."}), 201


# EDIT TOPIC
@app.route("/api/topics/<int:topic_id>", methods=["PUT"])
def edit_topic(topic_id):
    data = request.get_json(silent=True) or {}

    title = str(data.get("title", "")).strip()
    notes = str(data.get("notes", "")).strip()
    question = str(data.get("question", "")).strip()
    answer = str(data.get("answer", "")).strip()

    if not all([title, question, answer]):
        return jsonify({"error": "Fill all required fields."}), 400

    if not database.update_topic(
        topic_id, title, notes, question, answer
    ):
        return jsonify({"error": "Topic not found."}), 404

    return jsonify({"message": "Topic updated successfully."})


# DELETE TOPIC
@app.route("/api/topics/<int:topic_id>", methods=["DELETE"])
def remove_topic(topic_id):
    if not database.delete_topic(topic_id):
        return jsonify({"error": "Topic not found."}), 404

    return jsonify({"message": "Topic deleted successfully."})


# REVISION PAGE
@app.route("/revision")
def revision():
    today = date.today().isoformat()

    due_topics = [
        dict(topic) for topic in database.get_topics()
        if topic["next_review"] <= today
    ]

    return render_template("revision.html", topics=due_topics)


# SAVE REVISION SCORE
@app.route("/api/topics/<int:topic_id>/review", methods=["POST"])
def review_topic(topic_id):
    data = request.get_json(silent=True) or {}
    score = data.get("score")

    if type(score) is not int or not 0 <= score <= 100:
        return jsonify({"error": "Score must be between 0 and 100."}), 400

    if database.get_topic(topic_id) is None:
        return jsonify({"error": "Topic not found."}), 404

    if score >= 80:
        days = 7
    elif score >= 50:
        days = 3
    else:
        days = 1

    next_review = (
        date.today() + timedelta(days=days)
    ).isoformat()

    database.save_review(topic_id, score, next_review)

    return jsonify({
        "message": "Revision saved successfully.",
        "next_review": next_review,
        "interval": days
    })


# REVISION HISTORY
@app.route("/history")
def history():
    records = database.get_history()
    return render_template("history.html", records=records)


# ANALYTICS
@app.route("/analytics")
def analytics():
    stats = database.get_dashboard()
    scores = [dict(row) for row in database.get_score_data()]

    return render_template(
        "analytics.html",
        stats=stats,
        scores=scores
    )


# DAILY GOAL
@app.route("/api/goal", methods=["POST"])
def set_goal():
    data = request.get_json(silent=True) or {}
    goal = data.get("goal")

    if type(goal) is not int or not 1 <= goal <= 50:
        return jsonify({"error": "Goal must be between 1 and 50."}), 400

    database.update_goal(goal)

    return jsonify({"message": "Daily goal updated successfully."})


if __name__ == "__main__":
    app.run(debug=True)
