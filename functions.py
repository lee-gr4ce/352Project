# List of helper functions for app.py

import json
import os
import requests
from datetime import date, timedelta

HISTORY_FILE = "data/weekly_history.json" # for saving weekly screen time data and recommendations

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
        "Other Communication"
    ],

    "Productivity": [
        "Office 365",
        "Google Drive",
        "Calendar",
        "Slack",
        "Other Productivity"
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

# CREATING WEIGHTS FOR RECOMMENDATIONS
def calculate_weights(questionnaire_data):

    # Beginning weights for each recommendation category
    weights = {
        "Academic performance": 0,
        "Professional development": 0,
        "Time management and productivity": 0,
        "Mental and physical wellness": 0,
        "Personal development": 0
    }
    # WEIGHTS FOR DETERMINING GOAL AND FOCUS OF RECOMMENDATIONS
   
    # QUESTION 1: Primary responsibility
    responsibility_weights = {
        "Academic responsibilities": {
            "Academic performance": 5,
            "Time management and productivity": 3,
            "Mental and physical wellness": 1
        },

        "Work or career responsibilities": {
            "Professional development": 5,
            "Time management and productivity": 3,
            "Mental and physical wellness": 1
        },

        "Personal responsibilities": {
            "Time management and productivity": 3,
            "Mental and physical wellness": 2,
            "Personal development": 5
        },

        "Family responsibilities": {
            "Time management and productivity": 3,
            "Mental and physical wellness": 2,
            "Personal development": 5
        },

        "No upcoming deadlines or responsibilities": {}
    }

    # QUESTION 2: Upcoming deadlines
    deadline_weights = {
        "Exams or quizzes": {
            "Academic performance": 5,
            "Time management and productivity": 3,
            "Mental and physical wellness": 2
        },

        "School assignments or projects": {
            "Academic performance": 5,
            "Time management and productivity": 4
        },

        "Work-related deadlines": {
            "Professional development": 4,
            "Time management and productivity": 5,
            "Mental and physical wellness": 1
        },

        "Job interview or application": {
            "Professional development": 5,
            "Time management and productivity": 3,
            "Mental and physical wellness": 2
        },

        "Family or personal commitments": {
            "Time management and productivity": 4,
            "Mental and physical wellness": 1,
            "Personal development": 5
        },

        "No upcoming deadlines or responsibilities": {}
    }

    # QUESTION 3: Urgency multiplier
    urgency_weights = {
        "Within 24 hours": 3.0,
        "Within 2–3 days": 2.5,
        "Within a week": 2.0,
        "Within a month": 1.5,
        "More than a month away": 1.0,
        "No specific deadline": 1.0
    }

    # QUESTION 5: Desired focus areas
    focus_weights = {
        "Studying or learning": {
            "Academic performance": 5,
            "Professional development": 2,
            "Time management and productivity": 3
        },

        "Exercising or fitness": {
            "Mental and physical wellness": 5,
            "Personal development": 2
        },

        "Developing professional skills": {
            "Professional development": 5,
            "Time management and productivity": 3,
            "Personal development": 2
        },

        "Spending time with family and friends": {
            "Mental and physical wellness": 2,
            "Personal development": 5
        },

        "Pursuing hobbies": {
            "Mental and physical wellness": 2,
            "Personal development": 5
        },

        "Resting and relaxing": {
            "Time management and productivity": 1,
            "Mental and physical wellness": 5
        }
    }

    # QUESTION 12: Motivation
    motivation_weights = {
        "I spend too much time scrolling.": {
            "Time management and productivity": 5,
            "Mental and physical wellness": 2
        },

        "I get distracted from school or work.": {
            "Academic performance": 3,
            "Professional development": 3,
            "Time management and productivity": 5
        },

        "I want to become more productive.": {
            "Academic performance": 4,
            "Professional development": 4,
            "Time management and productivity": 5,
            "Personal development": 2
        },

        "I want to focus on my personal goals.": {
            "Academic performance": 2,
            "Professional development": 2,
            "Time management and productivity": 2,
            "Personal development": 5
        },

        "I want to develop healthier digital habits.": {
            "Time management and productivity": 3,
            "Mental and physical wellness": 5
        },

        "I want more time for offline activities.": {
            "Mental and physical wellness": 3,
            "Personal development": 5
        }
    }

    # Retrieve the user's questionnaire answers
    responsibility = questionnaire_data.get(
        "biggest_responsibility", ""
    )

    deadlines = questionnaire_data.get(
        "upcoming_deadlines", []
    )

    deadline_timing = questionnaire_data.get(
        "deadline_timing", ""
    )

    focus_areas = questionnaire_data.get(
        "focus_areas", []
    )

    motivation = questionnaire_data.get(
        "reason", ""
    )

    # Calculate QUESTION 1 weights
    selected_weights = responsibility_weights.get(
        responsibility, {}
    )

    for category, points in selected_weights.items():
        weights[category] += points

    # Retrieve QUESTION 3 urgency multiplier
    urgency = urgency_weights.get(deadline_timing, 1.0)

    # Calculate QUESTION 2 weights with urgency
    for deadline in deadlines:

        selected_weights = deadline_weights.get(deadline, {})

        for category, points in selected_weights.items():
            weights[category] += points * urgency

    # Calculate QUESTION 5 weights
    for focus in focus_areas:

        selected_weights = focus_weights.get(focus, {})

        for category, points in selected_weights.items():
            weights[category] += points

    # Calculate QUESTION 12 weights
    selected_weights = motivation_weights.get(motivation, {})

    for category, points in selected_weights.items():
        weights[category] += points

    # Return the final recommendation goal scores
    return weights

# ================================================================================================================
# TESTING WEIGHT CALCULATION
"""
if __name__ == "__main__":

    sample_questionnaire = {
        "biggest_responsibility": "Family responsibilities",

        "upcoming_deadlines": [
            "Exams or quizzes"
        ],

        "deadline_timing": "Within 24 hours",

        "focus_areas": [
            "Studying or learning",
            "Exercising or fitness",
            "Resting and relaxing"
        ],

        "reason": "I want to become more productive."
    }

    weights = calculate_weights(sample_questionnaire)

    for category, points in weights.items():
        print(category, ":", points)
"""
# =================================================================================================================

def generate_goal_tips(top_goals):

    goal_tips = {
        "Academic performance": [
            "Establish distraction-free study sessions.",
            "Replace recreational screen time with reviewing course materials or practicing active recall.",
            "Limit distracting applications until academic tasks are completed."
        ],

        "Professional development": [
            "Dedicate recovered screen time to developing career-related skills.",
            "Replace recreational scrolling with professional learning opportunities.",
            "Allocate time toward networking, career planning, or building a professional portfolio."
        ],

        "Time management and productivity": [
            "Create a daily schedule that prioritizes important responsibilities.",
            "Use the Pomodoro technique to balance focused work and scheduled breaks.",
            "Establish designated times for checking nonessential applications."
        ],

        "Mental and physical wellness": [
            "Replace unnecessary screen time with exercise or outdoor activities.",
            "Establish a screen-free period before bedtime.",
            "Take regular breaks from electronic devices to rest and recharge."
        ],

        "Personal development": [
            "Dedicate recovered screen time to achieving personal goals.",
            "Replace recreational screen time with hobbies or creative activities.",
            "Create meaningful, phone-free interactions with family and friends."
        ]
    }

    tips = []

    # Number of recommendations for each goal
    recommendation_counts = [3, 2]

    # Generate recommendations for the top two goals
    for i, (category, points) in enumerate(top_goals):

        if points > 0:

            selected_tips = goal_tips.get(category, [])

            count = recommendation_counts[i]

            for tip in selected_tips[:count]:
                tips.append(tip)

    return tips

# =================================================================================================================
# RECOMMENDATION RANKING AND TIPS TESTING
'''
if __name__ == "__main__":

    top_goals = [
        ("Academic performance", 24.0),
        ("Time management and productivity", 21.0)
    ]

    tips = generate_goal_tips(top_goals)

    for tip in tips:
        print(tip)
'''
# =================================================================================================================

def generate_reduction_suggestions(category_totals, questionnaire_data, weekly_total):

    # Default category multipliers
    category_weights = {
        "Social Media": 1,
        "Gaming": 1,
        "Entertainment": 1,
        "Communication": 0.1,
        "Productivity": 0.1,
        "Shopping": 1,
        "Other": 0
    }

    # Q9 and Q10: Educational usage
    education_weights = {
        "Less than 15%": 1,
        "16–49%": 0.75,
        "50–74%": 0.5,
        "75–100%": 0.25
    }

    social = questionnaire_data.get("social_education_percentage")
    entertainment = questionnaire_data.get("entertainment_education_percentage")

    category_weights["Social Media"] = education_weights.get(social, 1)
    category_weights["Entertainment"] = education_weights.get(entertainment, 1)

    # Q8: Essential applications
    essential = questionnaire_data.get("essential_apps", [])

    if "Social media applications" in essential:
        category_weights["Social Media"] *= 0.5

    if ("Communication applications" in essential or
        "Work-related applications" in essential):
        category_weights["Communication"] *= 0.5

    if ("Productivity applications" in essential or
        "School or educational applications" in essential or
        "Work-related applications" in essential):
        category_weights["Productivity"] *= 0.5

    # Q11: Reduction goal in minutes
    reduction_targets = {
        "1–2 hours": 90,
        "3–5 hours": 240,
        "6–10 hours": 480,
        "More than 10 hours": 660,
        "Not sure": int(weekly_total * 0.1)
    }

    target = reduction_targets.get(
        questionnaire_data.get("reduction_goal"), 0
    )

    # Calculate weighted usage
    weighted_usage = {}

    for category, minutes in category_totals.items():
        weighted_usage[category] = minutes * category_weights.get(category, 0)

    total_weighted = sum(weighted_usage.values())

    suggestions = []

    if total_weighted == 0:
        return suggestions

    # Calculate recommended reductions
    for category, minutes in category_totals.items():

        reduction = round(
            weighted_usage[category] / total_weighted * target
        )

        reduction = min(reduction, minutes)

        if reduction > 0:
            suggestions.append({
                "category": category,
                "current_minutes": minutes,
                "reduction_minutes": reduction,
                "recommended_minutes": minutes - reduction
            })

    return suggestions

def generate_allocation_suggestions(questionnaire_data, recovered_time):

    focus_areas = questionnaire_data.get("focus_areas", [])
    suggestions = []

    if not focus_areas or recovered_time <= 0:
        return suggestions

    minutes_per_activity = recovered_time // len(focus_areas)

    for activity in focus_areas:
        suggestions.append({
            "activity": activity,
            "minutes": minutes_per_activity
        })

    return suggestions

# YOUTUBE SEARCH QUERY
def generate_search_queries(questionnaire_data, keyword=""):

    interests = questionnaire_data.get("interests", [])
    rankings = questionnaire_data.get("recommendations", {})

    content_types = {
        "recommendation_short_videos": "short educational videos",
        "recommendation_tutorials": "tutorial",
        "recommendation_productivity": "productivity tips",
        "recommendation_time_management": "time management tips",
        "recommendation_mindfulness": "mindfulness"
    }

    # Use the highest-ranked recommendation type
    preferred_type = "tutorial"

    for recommendation, rank in rankings.items():
        if str(rank) == "1":
            preferred_type = content_types.get(
                recommendation, "tutorial"
            )

    # Prioritize the user's keyword
    if keyword.strip():
        interests = [keyword.strip()]

    queries = []

    for interest in interests:
        queries.append(interest + " " + preferred_type)

    return queries

# YOUTUBE VIDEO RETRIEVAL
def search_youtube(query, duration="any"):

    api_key = os.getenv("YOUTUBE_API_KEY")
    print("YouTube API key exists:", bool(api_key), flush=True)
    print("YouTube search query:", query, flush=True)

    if not api_key:
        return []

    url = "https://www.googleapis.com/youtube/v3/search"

    parameters = {
        "part": "snippet",
        "q": query,
        "type": "video",
        "maxResults": 3,
        "videoDuration": duration,
        "key": api_key
    }

    try:
        response = requests.get(url, params=parameters, timeout=10)

        print("YouTube status code:", response.status_code, flush=True)

        if response.status_code != 200:
            print("YouTube error:", response.json().get("error", {}).get("message"), flush=True)

        response.raise_for_status()

        data = response.json()

        print("Videos found:", len(data.get("items", [])), flush=True)

    except requests.RequestException:
        print("YouTube API request failed.", flush=True)
        return []

    videos = []

    for item in data.get("items", []):

        video_id = item["id"]["videoId"]
        snippet = item["snippet"]

        videos.append({
            "title": snippet["title"],
            "channel": snippet["channelTitle"],
            "thumbnail": snippet["thumbnails"]["medium"]["url"],
            "url": "https://www.youtube.com/watch?v=" + video_id
        })

    return videos

# Create personalized recommendations
def create_recommendations(screen_time_data, questionnaire_data, keyword="", include_videos=True):

    # Calculate recommendation weights
    weights = calculate_weights(questionnaire_data)

    # Sort recommendation goals from highest to lowest
    ranked_goals = sorted(
        weights.items(),
        key=lambda item: item[1],
        reverse=True
    )
   
    # Select the top two recommendation goals
    top_goals = ranked_goals[:2]

    # Generate recommendations
    tips = generate_goal_tips(top_goals)

    # Print recommendations for testing
    for tip in tips:
        print(tip)

    for category, points in ranked_goals:
        print(category, ":", points)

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
    weekly_total = 0
    app_totals = {}
    category_totals = {}

    for day_data in screen_time_data.values():

        weekly_total += day_data.get("total_time", 0)

        for app in day_data.get("applications", []):

            name = app["name"]
            minutes = app.get("total_minutes", 0)
            category = app.get("category", "Other")

            # Calculate application totals
            app_totals[name] = app_totals.get(name, 0) + minutes

            # Calculate category totals
            category_totals[category] = category_totals.get(category, 0) + minutes

    #  Find all applications, sorted by weekly usage
    top_apps = sorted(
        app_totals.items(),
        key=lambda item: item[1],
        reverse=True
    )

        # Generate reduction recommendations
    reduction_suggestions = generate_reduction_suggestions(
        category_totals,
        questionnaire_data,
        weekly_total
    )

    # Calculate total recovered time
    recovered_time = sum(
        item["reduction_minutes"]
        for item in reduction_suggestions
    )

    allocation_suggestions = generate_allocation_suggestions(
    questionnaire_data,
    recovered_time
    )

    # Generate educational resources
    educational_resources = []

    if include_videos:

        queries = generate_search_queries(questionnaire_data, keyword)

        rankings = questionnaire_data.get("recommendations", {})

        duration = "any"

        if str(rankings.get("recommendation_short_videos")) == "1":
            duration = "short"

        for query in queries:

            videos = search_youtube(query, duration)

            if keyword.strip():
                educational_resources.extend(videos)

            elif videos:
                educational_resources.append(videos[0])

    return {
        "weights": weights,
        "ranked_goals": ranked_goals,
        "top_goals": top_goals,
        "weekly_total": weekly_total,
        "app_totals": app_totals,
        "category_totals": category_totals,
        "top_apps": top_apps,
        "reduction_goal": questionnaire_data.get("reduction_goal", ""),
        "focus_areas": questionnaire_data.get("focus_areas", []),
        "tips": tips,
        "reduction_suggestions": reduction_suggestions,
        "recovered_time": recovered_time,
        "allocation_suggestions": allocation_suggestions,
        "educational_resources": educational_resources
    }

# VALIDATES THAT THERE IS SCREEN TIME DATA FOR EACH DAY OF THE WEEK
def is_week_complete(screen_time_data):

    days = [
        "Monday", "Tuesday", "Wednesday",
        "Thursday", "Friday", "Saturday", "Sunday"
    ]

    for day in days:
        day_data = screen_time_data.get(day, {})

        if day_data.get("total_time", 0) <= 0:
            return False

    return True

def save_weekly_report(username, week, screen_time_data,
                       questionnaire_data, recommendations):

    history = load_data(HISTORY_FILE)

    if username not in history:
        history[username] = {}

    history[username][week] = {
        "screen_time": screen_time_data,
        "questionnaire": questionnaire_data,
        "recommendations": recommendations,
        "weekly_total": recommendations["weekly_total"],
        "recovered_time": recommendations["recovered_time"],
        "target_screen_time": (
            recommendations["weekly_total"]
            - recommendations["recovered_time"]
        )
    }

    save_data(HISTORY_FILE, history)

# CALCULATE WEEKLY IMPROVEMENT
def calculate_progress(history):

    reports = []

    for week, report in sorted(history.items()):

        reports.append({
            "week": week,
            "weekly_total": report["weekly_total"],
            "daily_average": report["weekly_total"] / 7,
            "target_screen_time": report["target_screen_time"],
            "improvement": 0,
            "goal_achieved": None
        })

    for i in range(1, len(reports)):

        previous = reports[i - 1]
        current = reports[i]

        current["improvement"] = (
            previous["weekly_total"] - current["weekly_total"]
        )

        previous_date = date.fromisoformat(previous["week"])
        current_date = date.fromisoformat(current["week"])

        if (current_date - previous_date).days == 7:

            current["goal_achieved"] = (
                current["weekly_total"]
                <= previous["target_screen_time"]
            )

    return reports