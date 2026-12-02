# 352Project

For running the project locally, create a secret key using: 

python -c "import secrets; print(secrets.token_hex(32))"

and paste it into a .env file using .env.example as a reference. Please add .env into a .gitignore file.

A .json file with an empty dictionary must also be created for user data storage.