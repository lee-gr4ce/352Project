# 352Project

For running the project locally, create a secret key using: 

python -c "import secrets; print(secrets.token_hex(32))" for windows
OR
python3 -c "import secrets; print(secrets.token_hex(32))" for MAC

RENAME .env.example to .env and paste the created secret key into the .env file.
    "SECRET_KEY = 'paste key here'"
    duplicate the 'data.example' folder, there should be two json files with empty dictionaries named ' questionnaire.json' and 'screen_time.json'

A .json file with an empty dictionary must also be created for user data storage.