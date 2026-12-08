# Python AI Assistant

Python AI Assistant is a production-style AI desktop assistant built with Python and Flet, integrated with Azure AI Foundry and Azure OpenAI. It combines a polished desktop chat experience with streamed responses, PIN-protected accounts, persistent multi-conversation history, and document-aware assistance. Users can upload supported documents, ask for summaries, and continue with follow-up questions grounded in the uploaded content.

## 🚀 Featured Capability: Document Intelligence

The assistant can:

- ✅ Upload PDF documents
- ✅ Analyze document content
- ✅ Generate summaries
- ✅ Answer questions about uploaded files
- ✅ Maintain conversation context
- ✅ Use Azure AI Foundry for reasoning

### 📄 File Upload and Document Analysis

<img src="screenshots/file-upload-demo.png" width="1000" alt="AI assistant analyzing uploaded PDF documents">

Example workflow:

1. Upload a PDF, certificate, report, CV, or study material.
2. Ask the assistant to summarize the content.
3. Ask follow-up questions.
4. Continue the conversation using the uploaded document as context.

## Why This Project Matters

For recruiters and hiring managers reviewing a junior developer portfolio, this project demonstrates the ability to bring cloud AI into a practical desktop application—not just experiment with a model. It connects a polished user experience to document processing, secure account access, and persistent multi-turn conversations, reflecting real-world software engineering concerns.

- Desktop application development
- Azure AI Foundry integration
- Document intelligence
- Authentication and security
- Persistent conversation management
- Real-world AI assistant capabilities

## Screenshots

### Secure Login

<img src="screenshots/login-screen.png" width="1000" alt="Secure login screen">

### Multi-Conversation Workspace

<img src="screenshots/chat-screen.png" width="1000" alt="Multiple conversation AI workspace">

### Dark Theme

<img src="screenshots/dark-chat-screen.png" width="1000" alt="Dark-themed AI assistant workspace">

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

### Azure AI Integration

- Azure AI Foundry
- Azure OpenAI
- Secure API configuration through environment variables

### Desktop Application Development

- Flet GUI
- Light and dark themes
- Responsive desktop experience

### AI Features

- Multi-conversation chat
- Conversation persistence
- Document upload and analysis
- Intelligent chat history
- Export chat history

### Security

- PBKDF2-HMAC-SHA256 hashing for account PINs, with per-account salts
- Secure environment-variable configuration
- API keys excluded from source control

### Quality

- Unit testing
- Mocked Azure provider tests
- Error handling and validation

## 🎓 Key Engineering Skills Demonstrated

- Python application architecture
- Azure AI Foundry integration
- Desktop GUI development with Flet
- Authentication and security practices
- File processing and document intelligence
- API integration and troubleshooting
- Unit testing and software quality
- Git and GitHub workflows
- AI application development using GitHub Copilot Agent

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

## Future Enhancements

- Further improvements to streaming AI responses (streaming is currently supported)
- Richer Markdown rendering (Markdown-formatted assistant chat is currently supported)
- Code syntax highlighting
- Voice interaction
- Additional document formats
- Cloud synchronization
