
from flask import Flask, render_template, redirect, url_for

app = Flask(__name__)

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
        "Reddit",
        "Other Social Media"
    ],

    "Gaming": [
        "All Games"
    ],

    "Entertainment": [
        "YouTube",
        "Netflix",
        "Disney+",
        "Twitch",
        "Other Entertainment"
    ],

    "Communication": [
        "Messages",
        "LINE",
        "WhatsApp",
        "Gmail"
    ],

    "Education": [
        "Canvas",
        "Lamakū",
        "Google Classroom"
    ],

    "Productivity": [
        "Microsoft 365",
        "Google Drive",
        "Notion"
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


# Starting page
@app.route("/")
def home():
    return redirect(url_for("screen_time", day="Monday"))


# Daily screen-time pages
@app.route("/screen_time/<day>")
def screen_time(day):

    # Check if the day is valid
    if day not in days:
        return redirect(url_for("screen_time", day="Monday"))

    day_index = days.index(day)

    # Empty dictionary until JSON storage is implemented
    current = {}

    return render_template(
        "screen_time.html",
        day=day,
        days=days,
        day_index=day_index,
        applications=applications,
        current=current
    )


# Run the Flask application
if __name__ == "__main__":
    app.run(debug=True)
