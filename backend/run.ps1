# Starts the backend API with full auto-reload.
#
# Why this script:
#   * --reload                 : restart the server when source files change.
#   * --reload-include ".env"  : ALSO restart when .env changes (uvicorn only
#                                watches *.py by default, so secrets/config
#                                edits would otherwise be ignored).
#   * --app-dir "$PSScriptRoot": import the app from the backend folder no
#                                matter which directory you run this from.
#
# Usage (from anywhere):
#   c:\Innowhyte\backend\run.ps1

& "$PSScriptRoot\.venv\Scripts\python.exe" -m uvicorn app.main:app `
    --reload `
    --reload-include ".env" `
    --app-dir "$PSScriptRoot" `
    --host 127.0.0.1 `
    --port 8000
