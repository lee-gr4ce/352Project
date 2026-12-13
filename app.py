import json
import os

from flask import Flask, render_template, redirect, url_for, request, session
from werkzeug.datastructures import MultiDict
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

# Create personalized recommendations
def create_recommendations():

   # Load saved information
   screen_time_data = load_data(SCREEN_TIME_FILE)
   questionnaire_data = load_data(QUESTIONNAIRE_FILE)

   # Calculate total weekly screen time and app usage
   weekly_total = 0
   app_totals = {}
   category_totals = {}

   for day_data in screen_time_data.values():
       weekly_total += day_data.get("total_time", 0)

       for app in day_data.get("applications", []):
           name = app["name"]
           minutes = app.get("total_minutes", 0)
           app_totals[name] = app_totals.get(name, 0) + minutes

   # Organize application usage by category
   for category, app_list in applications.items():

       category_totals[category] = sum(
           app_totals.get(name, 0) for name in app_list
       )

   # Find the five most-used applications
   top_apps = sorted(
       app_totals.items(),
       key=lambda item: item[1],
       reverse=True
   )[:5]

   # Create personalized suggestions
   tips = []

   if top_apps:
       top_app = top_apps[0][0]
       tips.append(
           f"You spend the most time on {top_app}. "
           "Try setting a daily time limit for this application."
       )

   # Give suggestions based on the most-used category
   if category_totals and max(category_totals.values()) > 0:

       top_category = max(
           category_totals,
           key=category_totals.get
       )

       category_tips = {
           "Social Media": "Try setting specific times to check social media instead of opening it throughout the day.",
           "Gaming": "Try planning gaming sessions ahead of time to balance entertainment with other activities.",
           "Entertainment": "Consider setting a limit for streaming and entertainment applications.",
           "Shopping": "Try turning off shopping notifications to reduce unnecessary app usage.",
           "Communication": "Set aside specific times to check non-urgent messages.",
           "Education": "Balance educational screen time with offline activities.",
           "Productivity": "Set specific times for productive tasks and take regular breaks.",
           "Other": "Review your application usage and identify which activities you can reduce."
       }
       tips.append(category_tips.get(top_category, ""))

   # Give suggestions based on the user's focus areas
   focus_tips = {
       "Studying or learning": "Schedule dedicated study sessions and keep distracting applications closed.",
       "Exercising or fitness": "Set aside time for exercise and consider keeping your phone away during workouts.",
       "Developing professional skills": "Use some of your available screen time for career development and learning.",
       "Spending time with family and friends": "Try creating phone-free time when spending time with others.",
       "Pursuing hobbies": "Set aside time for offline hobbies and activities.",
       "Resting and relaxing": "Create time to relax without constantly checking your phone."
   }

   focus_areas = questionnaire_data.get("focus_areas", [])

   for focus in focus_areas:
       if focus in focus_tips:
           tips.append(focus_tips[focus])

   # Create personalized time allocation suggestions
   time_allocation = {
       "Studying or learning": "Use your saved time to study, review notes, or learn something new.",
       "Exercising or fitness": "Set aside time for workouts, walking, or other physical activities.",
       "Developing professional skills": "Use your extra time to develop career skills.",
       "Spending time with family and friends": "Plan phone-free activities with family and friends.",
       "Pursuing hobbies": "Spend more time on hobbies such as reading, cooking, or creative activities.",
       "Resting and relaxing": "Use some of your saved time to relax and rest."
   }

   allocation_suggestions = []

   for focus in focus_areas:
       if focus in time_allocation:
           allocation_suggestions.append({
               "area": focus,
               "suggestion": time_allocation[focus]
           })

   # Create educational resource suggestions based on interests
   interest_resources = {
       "Business": [
           "Introduction to Business and Entrepreneurship",
           "Understanding Marketing and Finance"
       ],
       "Technology": [
           "Introduction to Technology and Programming",
           "Understanding Artificial Intelligence"
       ],
       "Health and fitness": [
           "Healthy Habits and Daily Exercise",
           "Understanding Nutrition and Wellness"
       ],
       "Science": [
           "Introduction to Scientific Discoveries",
           "Exploring Everyday Science"
       ],
       "Language learning": [
           "Building Vocabulary in a New Language",
           "Practicing Everyday Conversations"
       ],
       "Arts": [
           "Exploring Art and Creativity",
           "Introduction to Drawing and Design"
       ],
       "Personal development": [
           "Building Better Daily Habits",
           "Time Management and Productivity"
       ]
   }

   # Read the user's preferred recommendation types
   recommendation_type_fields = {
       "recommendation_short_videos": "Short-form videos (under 2 minutes)",
       "recommendation_tutorials": "Tutorials and learning resources",
       "recommendation_study": "Study techniques",
       "recommendation_fitness": "Fitness videos",
       "recommendation_creative": "Creative activities"
   }

   saved_rankings = questionnaire_data.get("recommendations", {})
   preferred_types = []
   for field, label in recommendation_type_fields.items():
       rank = saved_rankings.get(field)
       if rank:
           preferred_types.append((int(rank), label))

   # Sort recommendation types by the user's ranking
   preferred_types.sort(key=lambda item: item[0])

   # Use the user's first preference
   preferred_format = (
       preferred_types[0][1]
       if preferred_types
       else "Learning resource"
   )

   # Create educational resources based on selected interests
   educational_resources = []

   for interest in questionnaire_data.get("interests", []):
       resources = interest_resources.get(interest, [])
       for resource in resources:
           educational_resources.append({
               "interest": interest,
               "title": resource,
               "type": preferred_format
           })

   # Return all recommendation information
   return {
       "weekly_total": weekly_total,
       "top_apps": top_apps,
       "tips": tips,
       "reduction_goal": questionnaire_data.get("reduction_goal", ""),
       "focus_areas": focus_areas,
       "allocation_suggestions": allocation_suggestions,
       "educational_resources": educational_resources
   }

# Dashboard and analytics page
@app.route("/dashboard")
def dashboard():

    # Check if the user is logged in
    if "username" not in session:
        return redirect(url_for("home"))

    # Get the logged-in username
    username = session["username"]

    # Load saved screen-time information
    screen_time_data = load_data(SCREEN_TIME_FILE)

    # Retrieve the logged-in user's screen-time information
    screen_time_data = screen_time_data.get(username, {})

    # Calculate daily screen time, weekly total, and app usage
    daily_totals = []
    weekly_total = 0
    app_totals = {}
    category_totals = {}

    for day in days:
        day_data = screen_time_data.get(day, {})
        daily_minutes = day_data.get("total_time", 0)

        daily_totals.append({
            "day": day,
            "minutes": daily_minutes
        })

        weekly_total += daily_minutes

        for app in day_data.get("applications", []):
            name = app.get("name", "Unknown")
            minutes = app.get("total_minutes", 0)
            app_totals[name] = app_totals.get(name, 0) + minutes

    # Calculate the average using days that have been entered
    completed_days = sum(
        1 for day in days if day in screen_time_data
    )

    daily_average = (
        weekly_total / completed_days if completed_days > 0 else 0
    )

    # Organize app usage by category
    for category, app_list in applications.items():
        category_totals[category] = sum(
            app_totals.get(name, 0) for name in app_list
        )

    # Find the five most-used applications
    top_apps = sorted(
        app_totals.items(),
        key=lambda item: item[1],
        reverse=True
    )[:5]

    # Find the largest daily value for the bar chart
    max_daily_minutes = max(
        [item["minutes"] for item in daily_totals] + [1]
    )

    return render_template(
        "dashboard.html",
        daily_totals=daily_totals,
        weekly_total=weekly_total,
        daily_average=daily_average,
        completed_days=completed_days,
        top_apps=top_apps,
        category_totals=category_totals,
        max_daily_minutes=max_daily_minutes
    )

# Recommendations page
@app.route("/recommendations")
def recommendations():

   recommendation_data = create_recommendations()

   return render_template(
       "recommendations.html",
       data=recommendation_data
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

            # Get purpose percentages
            app_education = request.form.getlist("app_education")
            app_entertainment = request.form.getlist("app_entertainment")
            app_social = request.form.getlist("app_social")
            app_work = request.form.getlist("app_work")
            app_other = request.form.getlist("app_other")

            # Get custom application information
            custom_app_names = request.form.getlist("custom_app_name")
            custom_app_purposes = request.form.getlist("custom_app_purpose")

            # Make sure all five application entries were submitted
            if not (
                len(app_names) == 5
                and len(app_hours) == 5
                and len(app_minutes) == 5
                and len(app_education) == 5
                and len(app_entertainment) == 5
                and len(app_social) == 5
                and len(app_work) == 5
                and len(app_other) == 5
                and len(custom_app_names) == 5
                and len(custom_app_purposes) == 5
            ):
                raise ValueError

            selected_apps = []
            recorded_time = 0

            # Applications that require purpose percentages
            multifunctional_apps = [
                "TikTok",
                "Instagram",
                "Facebook",
                "Snapchat",
                "X",
                "Other Social Media",
                "YouTube",
                "Netflix",
                "Disney+",
                "Other Entertainment"
            ]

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

                # Store percentage breakdowns
                purposes = {}

                if selection in multifunctional_apps:

                    purpose_values = {
                        "Education / Learning": app_education[i],
                        "Entertainment / Relaxation": app_entertainment[i],
                        "Socializing / Communication": app_social[i],
                        "Work / Productivity": app_work[i],
                        "Other": app_other[i]
                    }

                    purpose_total = 0

                    for purpose, value in purpose_values.items():

                        percentage = int(value or 0)

                        if not 0 <= percentage <= 100:
                            raise ValueError

                        purposes[purpose] = percentage
                        purpose_total += percentage

                    if app_total > 0 and purpose_total != 100:

                        return render_template(
                            "screen_time.html",
                            day=day,
                            days=days,
                            day_index=day_index,
                            applications=applications,
                            current=current,
                            error=(
                                f"The purpose percentages for {display_name} "
                                f"must add up to 100%. "
                                f"You entered {purpose_total}%."
                            )
                        )

                    if app_total == 0 and purpose_total != 0:
                        raise ValueError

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
                    "purposes": purposes,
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

            # Check application usage against total screen time
            if recorded_time > total_time:

                return render_template(
                    "screen_time.html",
                    day=day,
                    days=days,
                    day_index=day_index,
                    applications=applications,
                    current=current,
                    error=(
                        f"Your combined application usage is "
                        f"{recorded_time} minutes, but your total daily "
                        f"screen time is only {total_time} minutes."
                    )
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
@app.route("/skip-to-questionnaire")
def skip_to_questionnaire():
    return redirect(url_for("questionnaire"))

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
        if len(interests) != 3:
            errors["interests"] = "Please select exactly 3 topics."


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

    recommendation_fields = {
        "Short-form videos (under 2 minutes)": "recommendation_short_videos",
        "Tutorials and learning resources": "recommendation_tutorials",
        "Study techniques": "recommendation_study",
        "Fitness videos": "recommendation_fitness",
        "Creative activities": "recommendation_creative"
    }

    for label, field in recommendation_fields.items():
        rank = saved_rankings.get(label)

        if rank is not None:
            form_data.add(field, str(rank))

    return render_template(
        "questionnaire.html",
        errors={},
        form_data=form_data
    )

# Run the Flask application
if __name__ == "__main__":
    app.run(debug=True)