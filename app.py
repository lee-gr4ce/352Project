import json
import os

from flask import Flask, render_template, redirect, url_for, request, session
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from pathlib import Path

# Flask configuration
load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]

# Location of user account data
USERS_FILE = Path(__file__).resolve().parent / "users.json"

# Days of the week
days = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]

# Application categories
applications = {
    "Social Media": [
        "TikTok",
        "Instagram",
        "Facebook",
        "Snapchat",
        "X",
        "Other Social Media"
    ],

    "Gaming": [
        "All Games"
    ],

    "Entertainment": [
        "YouTube",
        "Netflix",
        "Disney+",
        "Other Entertainment"
    ],

    "Communication": [
        "Messages",
        "WhatsApp",
        "Gmail",
        "Other"
    ],

    "Productivity": [
        "Office 365",
        "Google Drive",
        "Calendar",
        "Slack"
    ],

    "Shopping": [
        "Amazon",
        "SHEIN",
        "Temu",
        "Other Shopping"
    ],

    "Other": [
        "Other Applications"
    ]
}

# STARTING AND LOGIN PAGE
@app.route("/", methods=["GET", "POST"]) 
def home():
    if request.method == "POST":

        username = request.form["username"].strip().lower()
        password = request.form["password"]

        # Load existing user accounts
        with open(USERS_FILE, "r") as file:
            users = json.load(file)

        # Check login credentials
        if username in users and check_password_hash(users[username], password):
        # in the json dictionary, if a username AND their passwords match, then user may move into ReFocus
            session.clear()
            session["username"] = username
            return redirect(url_for("screen_time", day="Monday"))

        # Display error if credentials are incorrect
        return render_template(
            "index.html",
            error="Invalid username or password."
        )
    return render_template("index.html")

# USER REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip().lower()
        password = request.form["password"]

        # Load existing user accounts
        with open(USERS_FILE, "r") as file:
            users = json.load(file)

        # Check if username is empty
        if not username:
            return render_template(
                "register.html",
                error="Please enter a username."
            )

        # Check if username already exists
        if username in users:
            return render_template(
                "register.html",
                error="Username already exists."
            )

        # Check password length
        if len(password) < 8:
            return render_template(
                "register.html",
                error="Password must be at least 8 characters."
            )

        # Add new user with a hashed password
        users[username] = generate_password_hash(password)

        # Save updated user accounts
        with open(USERS_FILE, "w") as file:
            json.dump(users, file, indent=4)
        return redirect(url_for("home"))
    return render_template("register.html")

# User logout
@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("home"))

# Daily screen-time pages
@app.route("/screen_time/<day>", methods=["GET", "POST"])
def screen_time(day):

    # Check if the user is logged in
    if "username" not in session:
        return redirect(url_for("home"))

    # Check if the day is valid
    if day not in days:
        return redirect(url_for("screen_time", day="Monday"))
    day_index = days.index(day)

    return render_template(
        "screen_time.html",
        day=day,
        days=days,
        day_index=day_index,
        applications=applications
    )

# Run the Flask application
if __name__ == "__main__":
    app.run(debug=True)