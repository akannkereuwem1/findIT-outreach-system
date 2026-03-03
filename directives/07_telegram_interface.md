# Directive 07: Telegram Interface Protocols

## 1. Authentication Strategy
The Bot Agent serves as a restricted interface for the Orchestrator.
- **Rule:** The bot MUST validate `message.from_user.id` against `ALLOWED_USER_ID` in `.env`.
- **Action:** If an unauthorized user interacts, log the attempt and silently ignore or reply "Access Denied."

## 2. Command Atomicity
- Each Telegram command must trigger a specific, isolated execution script.
- The Bot must not contain business logic; it only routes commands to `execution/` scripts.
- The Bot MUST be running on the local machine (Windows) to leverage the same file system and Python environment.

## 3. Asynchronous Feedback
- Long-running tasks (Search, Extraction) must run in a separate thread or subprocess to prevent blocking the bot's interface.
- Provide continuous feedback updates (e.g., "Starting search...", "Completed.").
- Stream standard output (stdout) from the subprocess back to the user periodically if possible, or send a summary at the end.

## 4. Emergency Halt
- The generic `/stop` command must contain functionality to terminate the specific running subprocess.
- This prevents runaway scraping or unintended email blasts.

## 5. Interaction Model
- **Menu Driven:** Use Inline Keyboards for primary actions (Find, Extract, Send, Status).
- **Context Aware:** Remember the last action to offer follow-up options (e.g., after finding 5 companies, offer "Extract Contacts").
