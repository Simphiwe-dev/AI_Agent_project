# Python AI Assistant

A beginner-friendly terminal and desktop assistant with PIN-based accounts, local JSON chat history, and an Azure OpenAI model deployed through Azure AI Foundry.

## Features

- Create an account and log in with a username and 4-12 digit PIN.
- PINs are salted and hashed; they are never saved as plain text.
- View, export, or delete your own saved chat history, log out, or quit.
- Use a modern Flet desktop interface for login, chat, history, and export.
- Toggle between light and dark themes; each account's preference is saved locally.
- Save accounts and conversations in JSON files under `data/`.
- Export chat history to a timestamped TXT file under `exports/`.
- Keep recent conversation context when asking the AI a follow-up question.
- Connect to Azure OpenAI with settings stored in a local `.env` file.

## Requirements

- Python 3.10 or newer
- An Azure AI Foundry project with an Azure OpenAI model deployment
- The deployment endpoint, key, and deployment name

## Setup on Windows

Open PowerShell in this project folder and run:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Open `.env` and fill in the Azure OpenAI endpoint, API key, and deployment name. Keep `.env` private; it is excluded from Git.
`load_settings()` reads `.env` from the project root when called. Existing process environment variables take precedence over values in the file.
For `AzureOpenAI`, set `AZURE_OPENAI_ENDPOINT` to the Azure resource root (for example, `https://your-resource-name.openai.azure.com/`); if the value ends in `/openai/v1`, the settings loader removes that suffix because the Azure client adds its own deployment route.

If PowerShell blocks virtual-environment activation, you can invoke the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m assistant_app
.\.venv\Scripts\python.exe -m assistant_app.gui
```

Start the desktop GUI with:

```powershell
python -m assistant_app.gui
```

## Setup on macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
```

Fill in the Azure OpenAI values in `.env`, then start the app:

```bash
python -m assistant_app
```

Start the desktop GUI with:

```bash
python -m assistant_app.gui
```

## Azure AI Foundry setup

1. In the [Azure AI Foundry portal](https://ai.azure.com/), open the project/resource where you will deploy a model.
2. Deploy an Azure OpenAI chat model and note the **deployment name**. The deployment name is not necessarily the model's catalog name.
3. Copy the Azure OpenAI endpoint and key for that deployment/resource.
4. Copy `.env.example` to `.env` and enter those values:

```dotenv
AZURE_OPENAI_ENDPOINT=https://your-resource-name.openai.azure.com/
AZURE_OPENAI_API_KEY=your_azure_openai_api_key
AZURE_OPENAI_DEPLOYMENT=your_deployment_name
AZURE_OPENAI_API_VERSION=2024-10-21
```

The application uses API-key authentication with the `AzureOpenAI` client from the `openai` package. The endpoint must be an Azure OpenAI resource endpoint supported by that client, not a Foundry project/agent endpoint or a serverless model endpoint. The API version defaults to `2024-10-21`; if your resource requires another supported version, set `AZURE_OPENAI_API_VERSION` accordingly. `AI_SYSTEM_PROMPT` remains optional.
The client retries failed requests at most twice (three total attempts). If a final 429 response is returned, its error message, response body, request ID, and response headers (including any retry-after headers) are logged.

Never commit or share the API key. The `.env` file is listed in `.gitignore`.

## First run

1. Choose **Create account** and provide a username plus a 4-12 digit PIN.
2. Log in using that username and PIN. You can retry up to three times before returning to the main menu.
3. Choose **Ask the assistant** and enter a prompt. In chat, use `/help` to list commands, `/history` to view recent messages, `/clear` to delete your history after confirmation, and `/back` to return to the session menu.
4. Choose **History** to view saved messages, **Export history** to write a TXT copy under `exports/`, or **Delete history** to remove your saved messages after confirmation.
5. Choose **Logout** to end the session, or **Quit** to exit.

The app creates `data/users.json`, `data/conversations.json`, and the `exports/` folder automatically as needed. These local files are ignored by Git. New chat messages include UTC timestamps; existing messages without recorded timestamps are labeled **Timestamp unavailable** in exports.

## Run the tests

```powershell
python -m unittest discover -s tests -v
```

The tests use Python's built-in `unittest` module and need no separate test dependency.
Provider tests mock the Azure client; they do not make a live Azure request. To verify a real connection, configure `.env`, start the app, log in, choose **Ask the assistant**, and send a prompt.

## Data and security notes

- Account PINs are stored as PBKDF2-HMAC-SHA256 hashes with random per-account salts.
- Chat history is stored locally as readable JSON. Do not use this app for sensitive conversations on a shared device.
- Exported TXT files are also stored locally in readable form under `exports/`.
- Prompts and recent chat context are sent to the Azure OpenAI deployment configured in `.env`.
- This starter app does not provide rate limiting, account recovery, or encryption of chat-history files.
