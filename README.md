# Open Terminal Chat Exporter

An Open WebUI Tool that saves a file from the selected Open Terminal to Open WebUI storage and links it to the current saved chat for sharing. It removes the Terminal copy only after file storage and chat linking are confirmed. Use `display_file` to show the saved file inline; its preview includes the download control.

**Open WebUI project page:** [Open Terminal Chat Exporter](https://openwebui.com/posts/open_terminal_chat_exporter_16af27d3) · **GitHub:** [linbanana/open-terminal-chat-exporter](https://github.com/linbanana/open-terminal-chat-exporter)

## How it works

1. Reads one file from the selected Open Terminal through Open WebUI's authorized machine connection.
2. Uploads the bytes to Open WebUI with `process=False`, so the file is not indexed into RAG.
3. Links the uploaded file to the current chat for shared-chat access, without adding a message attachment card.
4. Deletes the Terminal source only after the chat link is confirmed. If confirmation fails, the source is kept; if deletion is uncertain, the Tool reports partial success.
5. Returns the uploaded file ID as `display_path`, which the model can pass to `display_file`.

The uploaded copy is stored in Open WebUI file storage with RAG processing disabled. Open WebUI records its chat-file relationship for shared-chat access; exporting the chat JSON does not include the binary contents.

## Requirements

- Open WebUI with a selected Open Terminal machine and machine tools enabled.
- A saved chat with a current assistant message. Temporary chats are not supported.
- Open WebUI backend helpers `get_machine_file` and `get_machine_json`.
- The built-in `display_file` tool if the file should be shown inline after transfer.

## Compatibility

- **Source API reviewed:** Open WebUI v0.14.0.
- **Runtime status:** The Tool has not yet been tested against a live Open WebUI installation.
- Other Open WebUI versions may change the internal helper imports used by this Tool.

## Installation

1. In Open WebUI, open **Workspace → Tools** and create a Tool.
2. Paste the contents of [`tool.py`](tool.py) and save it.
3. Enable `transfer_terminal_file_to_chat` and the built-in `display_file` for the models that need them. Use **Model Defaults** for a global default; models with their own tool overrides may need both tools added there too.
4. Add a system instruction that calls `transfer_terminal_file_to_chat` for final files created on Open Terminal, then calls `display_file` with the returned `display_path`.

The Tool uses Open WebUI's bundled FastAPI and file-upload handler; it does not require extra Python packages.

### Tool Search

Tool Search is optional. If it is enabled and you want the exporter definition sent in full on every request, add `transfer_terminal_file_to_chat` to **Always Loaded Tools** under **Settings > Features > Tools**. Add `display_file` there only if **Defer Built-in Tools** is enabled and you also want to keep the preview tool loaded. Otherwise, Tool Search can discover deferred tools when needed.

## Usage

With the recommended system instruction enabled, a short request is enough; the model creates the file in Open Terminal, exports it, and displays it inline.

> Create a random one-slide PowerPoint presentation.

Example system instruction:

> For final files created on Open Terminal, call `transfer_terminal_file_to_chat` with the file's absolute path. If the result includes `display_path`, call `display_file` with that value. Do not add a separate Markdown download link; the preview has its own download control. Report whether the file was linked to the chat and whether the Terminal source was deleted according to the Tool result. If the user asks to keep the Terminal original, display it without transferring it.

The Tool can link the file to the chat without indexing it into RAG. The model can then display the file using `display_file` and the returned file ID.

## Limits and security

- One file per call; the path must be absolute.
- Maximum file size: **50 MiB**.
- The Tool can read files accessible to the selected Open Terminal machine for the current user.
- The Terminal source is deleted only after the saved-chat link is confirmed. If link confirmation fails, the source remains; if deletion cannot be verified, check the original file in Open Terminal.
- Deleting the Terminal source frees space in that Terminal home. It does not reduce total server storage because Open WebUI stores the uploaded copy.

## Validation status

The Tool source API was reviewed against Open WebUI v0.14.0. The maintainer has confirmed the short-prompt export and inline display workflow in a live Open WebUI test; other deployment versions have not been verified.

## Related tool

For files created by Open WebUI's browser-based Pyodide Code Interpreter, see the [Pyodide File Exporter project page](https://openwebui.com/posts/pyodide_file_exporter_9f5ccb0f).

## Open WebUI source references

- [`get_machine_file` and `get_machine_json`](https://github.com/open-webui/open-webui/blob/v0.14.0/backend/open_webui/utils/machines/__init__.py)
- [`upload_file_handler`](https://github.com/open-webui/open-webui/blob/v0.14.0/backend/open_webui/routers/files.py)
- [Built-in `display_file` tool documentation](https://docs.openwebui.com/features/extensibility/plugin/tools/)
