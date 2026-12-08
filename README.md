# Python AI Assistant

Python AI Assistant is a desktop assistant built with Python and Flet. It uses an Azure OpenAI model deployed through Azure AI Foundry to power conversational chat, with PIN-based accounts, local conversation history, and export tools.

## Quick Start

Requires Python 3.10+ and an Azure OpenAI deployment. From the project root, run these commands in PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Add your Azure OpenAI endpoint, API key, and deployment name to `.env`, then launch the desktop app:

```powershell
python -m assistant_app.gui
```

See the setup sections below for macOS/Linux instructions and additional configuration details.

## Screenshots

### Login Screen

<img src="screenshots/login-screen.png" alt="Sign-in screen for the Python AI Assistant desktop application" width="900">

### Chat Workspace

<img src="screenshots/chat-screen.png" alt="Chat workspace displaying a conversation in the Python AI Assistant" width="900">

### Dark Chat Workspace

<img src="screenshots/dark-chat-screen.png" alt="Dark-themed chat workspace in the Python AI Assistant" width="900">

## Latest Improvements

- Streamed assistant replies in a responsive desktop chat workspace.
- Create, switch between, rename, and delete conversations.
- Upload PDF, DOCX, and UTF-8 TXT files to ask questions about their contents.
- Browse conversation history and export conversations to TXT files.
- Switch between dark and light themes, with the preference saved per account.
- Sign in or create an account using a username and PIN.

## Features

- **Azure AI Foundry integration:** Send prompts to an Azure OpenAI deployment configured through environment settings; GUI responses stream into the chat as they arrive.
- **Flet desktop GUI:** Use the graphical interface for account access, Markdown-formatted assistant chat, conversation history, and exports. A terminal interface is also available.
- **PIN authentication:** Create an account and sign in with a username and 4-12 digit PIN. PINs are salted and hashed, never stored as plain text.
- **Chat sessions and history:** Create, select, rename, delete, and export individual conversations; titles are generated from each chat's first message. Review and export all saved history. Session titles and messages are stored locally in `data/conversations.json`, with existing history kept readable.
- **Document uploads:** Attach PDF, DOCX, and UTF-8 TXT files and ask questions about their extracted text. File contents are kept in memory for the active app session and are sent with questions, but are not added to saved chat history.
- **Export history:** Export saved conversations to timestamped TXT files.
- **Dark/light theme support:** Switch themes, with each account's preference saved locally.
- **Unit testing:** Run the built-in `unittest` suite for core application behavior.

## Technologies Used

- **Python 3.10+** for application logic and services
- **Flet** for the desktop user interface
- **Azure AI Foundry and Azure OpenAI** for AI responses
- **OpenAI Python SDK** for Azure OpenAI API access
- **python-dotenv** for local environment configuration
- **JSON** for local account preferences and conversation storage
- **unittest** for automated tests

## Technical Highlights

- **PIN protection:** Store PINs as PBKDF2-HMAC-SHA256 hashes with random per-account salts rather than as plain text.
- **Configurable Azure connection:** Load Azure OpenAI settings from `.env`, while allowing process environment variables to take precedence.
- **Resilient API calls:** Retry failed Azure OpenAI requests up to two times and log diagnostic details when a request ultimately returns HTTP 429.
- **Local persistence and exports:** Store accounts and conversations in JSON files and write chat exports as timestamped TXT files.
- **Testable integration:** Mock the Azure client in provider tests so they can run without making live Azure requests.

## What I Learned

Building this project gave me hands-on experience with:

- **Python development:** Organizing an application into reusable modules and working with configuration, storage, and service layers.
- **Azure AI Foundry:** Connecting an application to an Azure OpenAI deployment and managing endpoint and deployment settings.
- **Flet GUI development:** Creating a desktop experience with account flows, chat, history, and theme controls.
- **Git and GitHub:** Tracking project changes and maintaining a portfolio-ready repository.
- **GitHub Copilot Agent:** Using an AI coding agent to assist with development and project workflows.
- **Testing and debugging:** Writing and running unit tests, investigating issues, and validating application behavior.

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
