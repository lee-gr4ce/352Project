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

# Create data folder
os.makedirs("data", exist_ok=True)

SCREEN_TIME_FILE = "data/screen_time.json"
QUESTIONNAIRE_FILE = "data/questionnaire.json"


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


# Load saved information from JSON
def load_data(filename):

    try:
        with open(filename, "r", encoding="utf-8") as file:
            return json.load(file)

    except (FileNotFoundError, json.JSONDecodeError):
        return {}


# Save information to JSON
def save_data(filename, data):

    with open(filename, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


# Starting page
@app.route("/")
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

    # Load previously saved information
    screen_time_data = load_data(SCREEN_TIME_FILE)
    current = screen_time_data.get(day, {})

    # Process submitted screen-time information
    if request.method == "POST":

        try:
            # Get total daily screen time
            total_hours = int(request.form.get("total_hours", ""))
            total_minutes = int(request.form.get("total_minutes", ""))

            if total_hours < 0 or not 0 <= total_minutes <= 59:
                raise ValueError

            total_time = total_hours * 60 + total_minutes

            if total_time > 1440:
                raise ValueError

            # Get the five application entries
            app_names = request.form.getlist("app_name")
            app_hours = request.form.getlist("app_hours")
            app_minutes = request.form.getlist("app_minutes")

            if not (
                len(app_names) == 5
                and len(app_hours) == 5
                and len(app_minutes) == 5
            ):
                raise ValueError

            selected_apps = []
            recorded_time = 0

            # Create a list of valid applications
            valid_apps = [
                app
                for category in applications.values()
                for app in category
            ]

            # Process each application
            for i in range(5):

                name = app_names[i]
                hours = int(app_hours[i])
                minutes = int(app_minutes[i])

                if name not in valid_apps:
                    raise ValueError

                if hours < 0 or not 0 <= minutes <= 59:
                    raise ValueError

                app_total = hours * 60 + minutes
                recorded_time += app_total

                selected_apps.append({
                    "name": name,
                    "hours": hours,
                    "minutes": minutes,
                    "total_minutes": app_total
                })

            # Check for duplicate applications
            names = [item["name"] for item in selected_apps]

            if len(names) != len(set(names)):
                return render_template(
                    "screen_time.html",
                    day=day,
                    days=days,
                    day_index=day_index,
                    applications=applications,
                    current=current,
                    error="Please do not select the same application more than once."
                )

            # Check application usage against total screen time
            if recorded_time > total_time:
                return render_template(
                    "screen_time.html",
                    day=day,
                    days=days,
                    day_index=day_index,
                    applications=applications,
                    current=current,
                    error="Application usage cannot exceed total daily screen time."
                )

            # Save the day's information
            screen_time_data[day] = {
                "day": day,
                "total_hours": total_hours,
                "total_minutes": total_minutes,
                "total_time": total_time,
                "applications": selected_apps,
                "recorded_time": recorded_time,
                "remaining_time": total_time - recorded_time
            }

            save_data(SCREEN_TIME_FILE, screen_time_data)

            # Move to the next day
            if day_index < 6:
                next_day = days[day_index + 1]

                return redirect(
                    url_for("screen_time", day=next_day)
                )

            # After Sunday, open questionnaire
            return redirect(url_for("questionnaire"))

        except (ValueError, TypeError):
            return render_template(
                "screen_time.html",
                day=day,
                days=days,
                day_index=day_index,
                applications=applications,
                current=current,
                error="Please enter valid hours and minutes for all fields."
            )

    # Display the screen-time page
    return render_template(
        "screen_time.html",
        day=day,
        days=days,
        day_index=day_index,
        applications=applications,
        current=current,
        error=None
    )

# Skip screen-time inputs for testing
@app.route("/skip-to-questionnaire")
def skip_to_questionnaire():
    return redirect(url_for("questionnaire"))
# Questionnaire page
@app.route("/questionnaire", methods=["GET", "POST"])
def questionnaire():

    if request.method == "POST":

        upcoming_deadlines = request.form.getlist("upcoming_deadlines")
        focus_areas = request.form.getlist("focus_areas")
        interests = request.form.getlist("interests")
        essential_apps = request.form.getlist("essential_apps")

        # Validate required questions
        required_fields = [
            "biggest_responsibility",
            "status",
            "reduction_goal",
            "reason"
        ]

        for field in required_fields:
            if not request.form.get(field):
                return render_template(
                    "questionnaire.html",
                    error="Please answer all required questions."
                )

        # Validate Question 2
        if not upcoming_deadlines:
            return render_template(
                "questionnaire.html",
                error="Please answer Question 2."
            )

        no_deadlines = "No upcoming deadlines or responsibilities"

        if no_deadlines in upcoming_deadlines and len(upcoming_deadlines) > 1:
            return render_template(
                "questionnaire.html",
                error="Select the no-upcoming-deadlines option by itself."
            )

        # Validate Question 3
        deadline_timing = request.form.get("deadline_timing")

        if no_deadlines not in upcoming_deadlines and not deadline_timing:
            return render_template(
                "questionnaire.html",
                error="Please answer Question 3."
            )

        # Validate Question 4
        status = request.form.get("status")
        education_level = request.form.get("education_level")

        if status in ["Student", "Both a student and employed"] and not education_level:
            return render_template(
                "questionnaire.html",
                error="Please select your education level."
            )

        # Validate Question 5
        if len(focus_areas) != 3:
            return render_template(
                "questionnaire.html",
                error="Please select exactly 3 areas in Question 5."
            )

        # Validate Question 6
        if len(interests) != 3:
            return render_template(
                "questionnaire.html",
                error="Please select exactly 3 topics in Question 6."
            )

        # Get Question 7 rankings
        recommendations = {
            "Short-form videos (under 2 minutes)": request.form.get("recommendation_short_videos"),
            "Tutorials and learning resources": request.form.get("recommendation_tutorials"),
            "Study techniques": request.form.get("recommendation_study"),
            "Fitness videos": request.form.get("recommendation_fitness"),
            "Creative activities": request.form.get("recommendation_creative")
        }

        selected_ranks = [
            rank for rank in recommendations.values() if rank
        ]

        if len(selected_ranks) != 3 or set(selected_ranks) != {"1", "2", "3"}:
            return render_template(
                "questionnaire.html",
                error="Please rank exactly 3 recommendation types as 1st, 2nd, and 3rd."
            )

        # Validate Question 8
        if not essential_apps:
            return render_template(
                "questionnaire.html",
                error="Please select at least one option in Question 8."
            )

        # Save questionnaire answers
        answers = {
            "biggest_responsibility": request.form.get("biggest_responsibility"),
            "upcoming_deadlines": upcoming_deadlines,
            "deadline_timing": deadline_timing if deadline_timing else "No specific deadline",
            "status": status,
            "education_level": education_level,
            "focus_areas": focus_areas,
            "interests": interests,
            "recommendations": recommendations,
            "essential_apps": essential_apps,
            "reduction_goal": request.form.get("reduction_goal"),
            "reason": request.form.get("reason")
        }

        save_data(QUESTIONNAIRE_FILE, answers)

        # Return to Monday for now
        return render_template("complete.html")

    return render_template("questionnaire.html", error=None)

# Skip screen-time inputs for testing
@app.route("/skip-to-questionnaire")
def skip_to_questionnaire():
    return redirect(url_for("questionnaire"))
# Questionnaire page
@app.route("/questionnaire", methods=["GET", "POST"])
def questionnaire():

    if request.method == "POST":

        upcoming_deadlines = request.form.getlist("upcoming_deadlines")
        focus_areas = request.form.getlist("focus_areas")
        interests = request.form.getlist("interests")
        essential_apps = request.form.getlist("essential_apps")

        # Validate required questions
        required_fields = [
            "biggest_responsibility",
            "status",
            "reduction_goal",
            "reason"
        ]

        for field in required_fields:
            if not request.form.get(field):
                return render_template(
                    "questionnaire.html",
                    error="Please answer all required questions."
                )

        # Validate Question 2
        if not upcoming_deadlines:
            return render_template(
                "questionnaire.html",
                error="Please answer Question 2."
            )

        no_deadlines = "No upcoming deadlines or responsibilities"

        if no_deadlines in upcoming_deadlines and len(upcoming_deadlines) > 1:
            return render_template(
                "questionnaire.html",
                error="Select the no-upcoming-deadlines option by itself."
            )

        # Validate Question 3
        deadline_timing = request.form.get("deadline_timing")

        if no_deadlines not in upcoming_deadlines and not deadline_timing:
            return render_template(
                "questionnaire.html",
                error="Please answer Question 3."
            )

        # Validate Question 4
        status = request.form.get("status")
        education_level = request.form.get("education_level")

        if status in ["Student", "Both a student and employed"] and not education_level:
            return render_template(
                "questionnaire.html",
                error="Please select your education level."
            )

        # Validate Question 5
        if len(focus_areas) != 3:
            return render_template(
                "questionnaire.html",
                error="Please select exactly 3 areas in Question 5."
            )

        # Validate Question 6
        if len(interests) != 3:
            return render_template(
                "questionnaire.html",
                error="Please select exactly 3 topics in Question 6."
            )

        # Get Question 7 rankings
        recommendations = {
            "Short-form videos (under 2 minutes)": request.form.get("recommendation_short_videos"),
            "Tutorials and learning resources": request.form.get("recommendation_tutorials"),
            "Study techniques": request.form.get("recommendation_study"),
            "Fitness videos": request.form.get("recommendation_fitness"),
            "Creative activities": request.form.get("recommendation_creative")
        }

        selected_ranks = [
            rank for rank in recommendations.values() if rank
        ]

        if len(selected_ranks) != 3 or set(selected_ranks) != {"1", "2", "3"}:
            return render_template(
                "questionnaire.html",
                error="Please rank exactly 3 recommendation types as 1st, 2nd, and 3rd."
            )

        # Validate Question 8
        if not essential_apps:
            return render_template(
                "questionnaire.html",
                error="Please select at least one option in Question 8."
            )

        # Save questionnaire answers
        answers = {
            "biggest_responsibility": request.form.get("biggest_responsibility"),
            "upcoming_deadlines": upcoming_deadlines,
            "deadline_timing": deadline_timing if deadline_timing else "No specific deadline",
            "status": status,
            "education_level": education_level,
            "focus_areas": focus_areas,
            "interests": interests,
            "recommendations": recommendations,
            "essential_apps": essential_apps,
            "reduction_goal": request.form.get("reduction_goal"),
            "reason": request.form.get("reason")
        }

        save_data(QUESTIONNAIRE_FILE, answers)

        # Return to Monday for now
        return render_template("complete.html")

    return render_template("questionnaire.html", error=None)

# Run the Flask application
if __name__ == "__main__":
    app.run(debug=True)