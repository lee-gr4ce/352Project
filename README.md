# 352Project

For running the project locally, create a secret key using: 

python -c "import secrets; print(secrets.token_hex(32))" for windows
OR
python3 -c "import secrets; print(secrets.token_hex(32))" for MAC

RENAME .env.example to .env and paste the created secret key into the .env file.
    "SECRET_KEY = 'paste key here'"
    duplicate the 'data.example' folder, there should be two json files with empty dictionaries named ' questionnaire.json' and 'screen_time.json'

A .json file with an empty dictionary must also be created for user data storage.

Point Weight Scale for Recommendations
0 = not relevant
1 = slightly relevant
2 = indirectly relevant
3 = moderately relevant
4 = strongly relevant
5 = directly relevant

Question 3 Point Multiplier on Q2
Within 24 hours	        3.0
Within 2–3 days	        2.5
Within a week	        2.0
Within a month	        1.5
More than a month away	1.0
No specific deadline	1.0

Application Reduction Rules
Reduction weight
Less than 15%	1.00
16–49%	        0.75
50–74%	        0.50
75–100%	        0.25

Additional rules:
- Gaming and shopping receive normal reduction priority.
- Communication and productivity receive low reduction priority.
- Essential application categories receive an additional 50% reduction in their weight.
- Applications with higher usage are proportionally reduced.
- Recommended reductions cannot exceed estimated noneducational usage.