# 352Project

For running the project locally, create a secret key using: 

python -c "import secrets; print(secrets.token_hex(32))" for windows OR python3 -c "import secrets; print(secrets.token_hex(32))" for MAC

RENAME .env.example to '.env' and paste the created secret key into the .env file.
    - such as: "SECRET_KEY = 'paste key here'"
duplicate the 'data.example' folder, and rename the folder to 'data'. There should be three json files with empty dictionaries named ' questionnaire.json', 'screen_time.json', and 'weekly_history.json'

Program automatically creates a users.json if not data has already been used.

Point Weight Scale for Recommendations
- 0 = not relevant
- 1 = slightly relevant
- 2 = indirectly relevant
- 3 = moderately relevant
- 4 = strongly relevant
- 5 = directly relevant

Question 3 Point Multiplier on Q2
- Within 24 hours	        3.0
- Within 2–3 days	        2.5
- Within a week	            2.0
- Within a month	        1.5
- More than a month away	1.0
- No specific deadline	    1.0

Application Reduction Rules Reduction weight
- Less than 15%	    1.00
- 16–49%	        0.75
- 50–74%	        0.50
- 75–100%	        0.25

Additional rules for calculating screen time reduction:
- Gaming and shopping receive normal reduction priority.
- Communication and productivity receive low reduction priority.
- Essential application categories receive an additional 50% reduction in their weight.
- Applications with higher usage are proportionally reduced.
- Recommended reductions cannot exceed estimated noneducational usage.

For YouTube API search to work for showcasing videos, you must optain a key using Google's developer kit. Paste your secret YouTube API key into the variable "YOUTUBE_API_KEY" in the .env file.
