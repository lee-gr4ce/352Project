import json
import os

from flask import Flask, render_template, redirect, url_for, request, session
from werkzeug.datastructures import MultiDict
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from pathlib import Path
from datetime import date, timedelta
from functions import (applications, load_data, save_data, create_recommendations, is_week_complete, save_weekly_report, calculate_progress)

# Flask configuration
load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]

# Location of user account data
USERS_FILE = Path(__file__).resolve().parent / "users.json"
if not USERS_FILE.exists():
    save_data(USERS_FILE, {})

# Create data folder
os.makedirs("data", exist_ok=True)

SCREEN_TIME_FILE = "data/screen_time.json"
QUESTIONNAIRE_FILE = "data/questionnaire.json"
HISTORY_FILE = "data/weekly_history.json"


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

def build_dashboard_data(screen_time_data):
    daily_totals = []
    daily_app_usage = []
    weekly_total = 0
    app_totals = {}
    category_totals = {}

    for day in days:
        day_data = screen_time_data.get(day, {})
        daily_minutes = day_data.get("total_time", 0)

        daily_totals.append({"day": day, "minutes": daily_minutes})
        weekly_total += daily_minutes

        day_apps = []
        for entry in day_data.get("applications", []):
            name = entry.get("name", "Unknown")
            minutes = entry.get("total_minutes", 0)
            app_totals[name] = app_totals.get(name, 0) + minutes
            day_apps.append({"name": name, "minutes": minutes})

        daily_app_usage.append({
            "day": day,
            "total_minutes": daily_minutes,
            "applications": day_apps
        })

    completed_days = sum(1 for day in days if day in screen_time_data)
    daily_average = weekly_total / completed_days if completed_days > 0 else 0

    for category, app_list in applications.items():
        category_totals[category] = sum(
            app_totals.get(name, 0) for name in app_list
        )

    top_apps = sorted(app_totals.items(), key=lambda item: item[1], reverse=True)
    max_daily_minutes = max([item["minutes"] for item in daily_totals] + [1])

    return {
        "daily_totals": daily_totals,
        "daily_app_usage": daily_app_usage,
        "app_names": list(app_totals.keys()),
        "weekly_total": weekly_total,
        "daily_average": daily_average,
        "completed_days": completed_days,
        "top_apps": top_apps,
        "category_totals": category_totals,
        "application_priorities": [],
        "max_daily_minutes": max_daily_minutes,
    }


# Dashboard for the current week
@app.route("/dashboard")
def dashboard():
    if "username" not in session:
        return redirect(url_for("home"))

    username = session["username"]
    screen_time_data = load_data(SCREEN_TIME_FILE).get(username, {})

    return render_template(
        "dashboard.html",
        historical=False,
        **build_dashboard_data(screen_time_data)
    )


# Dashboard for a saved week
@app.route("/weekly-report/<week>/dashboard")
def weekly_dashboard(week):
    if "username" not in session:
        return redirect(url_for("home"))

    username = session["username"]
    report = load_data(HISTORY_FILE).get(username, {}).get(week)

    if not report:
        return redirect(url_for("progress"))

    return render_template(
        "dashboard.html",
        historical=True,
        report_week=week,
        **build_dashboard_data(report.get("screen_time", {}))
    )
# Recommendations page
@app.route("/recommendations")
def recommendations():

    if "username" not in session:
        return redirect(url_for("home"))

    username = session["username"]

    # Load the current user's saved information
    screen_time_data = load_data(SCREEN_TIME_FILE).get(username, {})
    questionnaire_data = load_data(QUESTIONNAIRE_FILE).get(username, {})

    keyword = request.args.get("keyword", "").strip()

    recommendation_data = create_recommendations(
        screen_time_data,
        questionnaire_data,
        keyword
    )

    # Default to the current week (Monday)
    today = date.today()
    default_week = today - timedelta(days=today.weekday())

    return render_template(
        "recommendations.html",
        data=recommendation_data,
        keyword=keyword,
        default_week=default_week.isoformat(),
        today=today.isoformat(),
        week_complete=is_week_complete(screen_time_data),
        error=request.args.get("error")
    )

    # Generate personalized recommendations
    recommendation_data = create_recommendations(
        screen_time_data,
        questionnaire_data
    )

    return render_template(
        "recommendations.html",
        data=recommendation_data
    )

@app.route("/save-report", methods=["POST"])
def save_report():

    if "username" not in session:
        return redirect(url_for("home"))

    username = session["username"]

    screen_time_data = load_data(SCREEN_TIME_FILE)
    questionnaire_data = load_data(QUESTIONNAIRE_FILE)

    user_screen_time = screen_time_data.get(username, {})
    user_questionnaire = questionnaire_data.get(username, {})

    # Check if all seven days are completed
    if not is_week_complete(user_screen_time):
        return redirect(url_for(
            "recommendations",
            error="Please complete all seven days before saving."
        ))

    # Check if questionnaire is completed
    if not user_questionnaire:
        return redirect(url_for(
            "recommendations",
            error="Please complete the questionnaire before saving."
        ))

    # Retrieve the selected week
    selected_week = request.form.get("week", "")

    try:
        selected_date = date.fromisoformat(selected_week)

        # Convert the selected date to Monday
        week = selected_date - timedelta(
            days=selected_date.weekday()
        )

        # Only block weeks that haven't started yet
        if week > date.today():
            raise ValueError

        week = week.isoformat()

    except ValueError:
        return redirect(url_for(
            "recommendations",
            error="Please select a valid week."
        ))

    # Don't overwrite a week that's already saved
    if week in load_data(HISTORY_FILE).get(username, {}):
        return redirect(url_for(
            "recommendations",
            error=f"You already saved a report for the week of {week}. Pick a different week."
        ))

    # Generate recommendations without YouTube videos
    recommendation_data = create_recommendations(
        user_screen_time,
        user_questionnaire,
        include_videos=False
    )

    # Exclude educational videos from saved data
    recommendation_data.pop("educational_resources", None)

    # Save the weekly report
    save_weekly_report(
        username,
        week,
        user_screen_time,
        user_questionnaire,
        recommendation_data
    )

    # Start a new week if requested
    if request.form.get("action") == "new_week":

        screen_time_data.pop(username, None)
        questionnaire_data.pop(username, None)

        save_data(SCREEN_TIME_FILE, screen_time_data)
        save_data(QUESTIONNAIRE_FILE, questionnaire_data)

        return redirect(url_for(
            "screen_time",
            day="Monday"
        ))

    return redirect(url_for("progress"))

# DISPLAYING PAST PROGRESS
@app.route("/progress")
def progress():

    if "username" not in session:
        return redirect(url_for("home"))

    username = session["username"]

    history = load_data(HISTORY_FILE)
    user_history = history.get(username, {})

    reports = calculate_progress(user_history)
    max_minutes = 1

    for report in reports:
        if report["weekly_total"] > max_minutes:
            max_minutes = report["weekly_total"]

    overall_improvement = 0
    percentage_improvement = 0

    if len(reports) >= 2:

        first_week = reports[0]["weekly_total"]
        latest_week = reports[-1]["weekly_total"]

        overall_improvement = first_week - latest_week

        if first_week > 0:
            percentage_improvement = (
                overall_improvement / first_week * 100
            )

    return render_template(
        "progress.html",
        reports=reports,
        overall_improvement=overall_improvement,
        percentage_improvement=percentage_improvement,
        max_minutes=max_minutes
    )

# WEEKLY REPORT
@app.route("/weekly-report/<week>")
def weekly_report(week):

    if "username" not in session:
        return redirect(url_for("home"))

    username = session["username"]

    history = load_data(HISTORY_FILE)

    report = history.get(username, {}).get(week)

    if not report:
        return redirect(url_for("progress"))

    return render_template(
        "recommendations.html",
        data=report["recommendations"],
        historical=True,
        report_week=week
    )

# Starting page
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

            session.clear()
            session["username"] = username

            # Check whether the user has previously saved a weekly report
            history = load_data(HISTORY_FILE)

            if history.get(username):
                return redirect(url_for("dashboard"))

            # Load the user's saved screen time information
            screen_time_data = load_data(SCREEN_TIME_FILE)
            user_screen_time = screen_time_data.get(username, {})

            # Find the first day that has not been completed
            for day in days:

                day_data = user_screen_time.get(day, {})

                if not day_data or day_data.get("total_time", 0) <= 0:
                    return redirect(url_for("screen_time", day=day))
                
            # Check if the user has completed the questionnaire
            questionnaire_data = load_data(QUESTIONNAIRE_FILE)

            if not questionnaire_data.get(username):
                return redirect(url_for("questionnaire"))

            # Both screen time and questionnaire are completed
            return redirect(url_for("dashboard"))
        
            # If all seven days are completed, redirect to dashboard
            return redirect(url_for("dashboard"))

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
    username = session["username"]

    # Load previously saved information
    screen_time_data = load_data(SCREEN_TIME_FILE)

    if username not in screen_time_data:
        screen_time_data[username] = {}

    current = screen_time_data[username].get(day, {})

    if request.method == "POST":

        print("Screen time POST received")
        print("Username:", username)
        print("Day:", day)

        try:
            # Get total daily screen time
            total_hours = int(request.form.get("total_hours", ""))
            total_minutes = int(request.form.get("total_minutes", ""))

            if total_hours < 0 or not 0 <= total_minutes <= 59:
                raise ValueError

            total_time = total_hours * 60 + total_minutes

            if total_time <= 0:
                return render_template(
                    "screen_time.html",
                    day=day,
                    days=days,
                    day_index=day_index,
                    applications=applications,
                    current=current,
                    error="Please enter a daily screen time greater than zero."
    )

            if total_time > 1440:
                raise ValueError

            # Get application information
            app_names = request.form.getlist("app_name")
            app_hours = request.form.getlist("app_hours")
            app_minutes = request.form.getlist("app_minutes")

            # Get custom application information
            custom_app_names = request.form.getlist("custom_app_name")
            custom_app_purposes = request.form.getlist("custom_app_purpose")

            # Make sure all five application entries were submitted
            if not (
                len(app_names) == 5
                and len(custom_app_names) == 5
                and len(custom_app_purposes) == 5
            ):
                raise ValueError

            selected_apps = []
            recorded_time = 0

            # Process each application
            for i in range(5):

                selection = app_names[i]

                if not selection:
                    raise ValueError

                # Find the application's category
                category = next(
                    (
                        category_name
                        for category_name, app_list in applications.items()
                        if selection in app_list
                    ),
                    None
                )

                if category is None:
                    raise ValueError

                # Get hours and minutes
                hours = int(app_hours[i] or 0)
                minutes = int(app_minutes[i] or 0)

                if hours < 0 or not 0 <= minutes <= 59:
                    raise ValueError

                app_total = hours * 60 + minutes
                recorded_time += app_total

                # Get custom application name when needed
                custom_name = ""
                custom_purpose = None

                needs_custom_name = (
                    selection in [
                        "Other Social Media",
                        "Other Entertainment",
                        "Other Shopping",
                        "Other Applications"
                    ]
                    or (selection == "Other" and category == "Communication")
                )

                if needs_custom_name:

                    custom_name = custom_app_names[i].strip()

                    if not custom_name:
                        raise ValueError

                # Other Applications requires one main purpose
                if selection == "Other Applications":

                    custom_purpose = custom_app_purposes[i]

                    valid_purposes = [
                        "Education / Learning",
                        "Entertainment / Relaxation",
                        "Socializing / Communication",
                        "Work / Productivity",
                        "Other"
                    ]

                    if custom_purpose not in valid_purposes:
                        raise ValueError

                # Use the custom name as the displayed app name
                display_name = custom_name if needs_custom_name else selection

                # Save the application
                selected_apps.append({
                    "name": display_name,
                    "selection": selection,
                    "custom_name": custom_name,
                    "is_custom": needs_custom_name,
                    "category": category,
                    "hours": hours,
                    "minutes": minutes,
                    "total_minutes": app_total,
                    "purpose": custom_purpose
                })

            # Check for duplicate application names
            names = [
                item["name"].strip().lower()
                for item in selected_apps
            ]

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

             # Check that application usage matches total screen time
            if recorded_time != total_time:

                diff = abs(total_time - recorded_time)
                diff_hours, diff_minutes = divmod(diff, 60)

                if recorded_time > total_time:
                    message = (
                        f"Your applications add up to {diff_hours}h "
                        f"{diff_minutes}m MORE than your total daily "
                        f"screen time. Please lower an app's time."
                    )
                else:
                    message = (
                        f"Your applications add up to {diff_hours}h "
                        f"{diff_minutes}m LESS than your total daily "
                        f"screen time. Please add the missing time to "
                        f"an app."
                    )

                return render_template(
                    "screen_time.html",
                    day=day,
                    days=days,
                    day_index=day_index,
                    applications=applications,
                    current=current,
                    error=message
                )

            # Save the day's information
            screen_time_data[username][day] = {
                "day": day,
                "total_hours": total_hours,
                "total_minutes": total_minutes,
                "total_time": total_time,
                "applications": selected_apps,
                "recorded_time": recorded_time,
                "remaining_time": total_time - recorded_time
            }

            save_data(SCREEN_TIME_FILE, screen_time_data)

            print("Saved day:", day)
            print("Saved user:", username)
            print("File location:", Path(SCREEN_TIME_FILE).resolve())

            # Check whether the user wants to skip remaining days
            action = request.form.get("action")

            if action == "skip":
                return redirect(url_for("questionnaire"))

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
""" @app.route("/skip-to-questionnaire")
def skip_to_questionnaire():
    return redirect(url_for("questionnaire"))
"""

# Questionnaire page
@app.route("/questionnaire", methods=["GET", "POST"])
def questionnaire():

    # Check if the user is logged in
    if "username" not in session:
        return redirect(url_for("home"))

    # Get the logged-in username
    username = session["username"]

    # Load existing questionnaire data
    questionnaire_data = load_data(QUESTIONNAIRE_FILE)
    saved_answers = questionnaire_data.get(username, {})

    if request.method == "POST":
        print("POST request received") # TEST TO CONFIRM FORM SUBMISSION
        print("Logged-in user:", username)
       
       # Get submitted answers
        upcoming_deadlines = request.form.getlist("upcoming_deadlines")
        focus_areas = request.form.getlist("focus_areas")
        interests = request.form.getlist("interests")
        essential_apps = request.form.getlist("essential_apps")

        # Store all errors by question
        errors = {}

        # Validate required questions
        required_fields = {
            "biggest_responsibility": "Please select your primary responsibility.",
            "status": "Please select your current status.",
            "reduction_goal": "Please select your reduction goal.",
            "reason": "Please select your main reason."
        }

        for field, message in required_fields.items():
            if not request.form.get(field):
                errors[field] = message

        # Validate Question 2
        no_deadlines = "No upcoming deadlines or responsibilities"

        if not upcoming_deadlines:
            errors["upcoming_deadlines"] = "Please select at least one option."

        elif no_deadlines in upcoming_deadlines and len(upcoming_deadlines) > 1:
            errors["upcoming_deadlines"] = "Select the no-upcoming-deadlines option by itself."


        # Validate Question 3
        deadline_timing = request.form.get("deadline_timing")

        if upcoming_deadlines and no_deadlines not in upcoming_deadlines and not deadline_timing:
            errors["deadline_timing"] = "Please select when your next deadline is."


        # Validate Question 4
        status = request.form.get("status")
        education_level = request.form.get("education_level")

        if status in ["Student", "Both a student and employed"] and not education_level:
            errors["education_level"] = "Please select your education level."

        elif status in ["Employed", "Self-employed", "Neither"]:
            if education_level and education_level != "Not applicable":
                errors["education_level"] = "Please select Not applicable if you are not currently a student."

        # Validate Question 5
        if len(focus_areas) != 3:
            errors["focus_areas"] = "Please select exactly 3 areas."


        # Validate Question 6
        if len(interests) < 1 or len(interests) > 3:
            errors["interests"] = "Please select between 1 and 3 topics."

        # Get Question 7 rankings
        recommendation_fields = [
            "recommendation_short_videos",
            "recommendation_tutorials",
            "recommendation_productivity",
            "recommendation_time_management",
            "recommendation_mindfulness"
        ]

        recommendations = {
            field: request.form.get(field)
            for field in recommendation_fields
        }

        selected_ranks = [
            rank for rank in recommendations.values() if rank
        ]

        # Validate Question 7
        if len(selected_ranks) != 3 or set(selected_ranks) != {"1", "2", "3"}:
            errors["recommendations"] = "Please rank exactly 3 recommendation types. Use each rank once."


        # Validate Question 8
        if not essential_apps:
            errors["essential_apps"] = "Please select at least one option."
        # Display all validation errors
        if errors:
            return render_template(
                "questionnaire.html",
                errors=errors,
                form_data=request.form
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
            "social_education_percentage": request.form.get("social_education_percentage", ""),
            "entertainment_education_percentage": request.form.get("entertainment_education_percentage", ""),
            "reduction_goal": request.form.get("reduction_goal"),
            "reason": request.form.get("reason")
        }

        # Store questionnaire answers under the logged-in username
        questionnaire_data[username] = answers

        # Save all questionnaire data
        save_data(QUESTIONNAIRE_FILE, questionnaire_data)

        # Return to completion page
        return render_template("complete.html")

    # Prepare previously saved questionnaire answers
    form_data = MultiDict()

    for field, value in saved_answers.items():

        if field == "recommendations":
            continue

        if isinstance(value, list):
            for option in value:
                form_data.add(field, option)

        elif value is not None:
            form_data.add(field, value)

    # Retrieve saved recommendation rankings
    saved_rankings = saved_answers.get("recommendations", {})

    recommendation_fields = [
        "recommendation_short_videos",
        "recommendation_tutorials",
        "recommendation_productivity",
        "recommendation_time_management",
        "recommendation_mindfulness"
    ]

    for field in recommendation_fields:
        rank = saved_rankings.get(field)

        if rank is not None:
            form_data.add(field, str(rank))
    
    # Display the questionnaire page
    return render_template(
        "questionnaire.html",
        errors={},
        form_data=form_data
    )

# Run the Flask application
if __name__ == "__main__":
    app.run(debug=True)