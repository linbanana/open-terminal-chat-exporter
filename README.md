# Open Terminal Chat Exporter

An Open WebUI Tool that copies a file from the selected Open Terminal into the current saved chat. It removes the Terminal copy only after Open WebUI confirms that the chat message has the attachment.

**Repository:** [github.com/linbanana/open-terminal-chat-exporter](https://github.com/linbanana/open-terminal-chat-exporter)

The uploaded copy is saved in Open WebUI file storage with RAG processing disabled. The model can then display it using Open WebUI's `display_file` tool and the returned file ID.

## How it works

1. Reads one file from the selected Open Terminal through Open WebUI's authorized machine connection.
2. Uploads the bytes to Open WebUI with `process=False`, so the file is not indexed into RAG.
3. Adds the uploaded file ID to the current assistant message in the saved chat.
4. Deletes the Terminal source only after the chat attachment is confirmed.
5. Returns the uploaded file ID as `display_path`; the model can pass it to `display_file`.

If the chat attachment cannot be confirmed, the Terminal source is left in place. If Terminal deletion has an uncertain result, the Tool reports partial success instead of claiming the source was removed.

## Requirements

- Open WebUI with a selected Open Terminal machine and machine tools enabled.
- A saved chat with a current assistant message.
- Open WebUI backend helpers `get_machine_file` and `get_machine_json`.
- The built-in `display_file` tool if the file should be shown inline after transfer.

## Compatibility

- **Source API reviewed:** Open WebUI v0.14.0.
- **Runtime status:** The Tool has not yet been tested against a live Open WebUI installation.
- Other Open WebUI versions may change the internal helper imports used by this Tool.

## Install

1. In Open WebUI, open **Workspace → Tools** and create a Tool.
2. Paste the contents of [`tool.py`](tool.py) and save it.
3. Enable `transfer_terminal_file_to_chat` and the built-in `display_file` for the models that need them. Use **Model Defaults** for a global default; models with their own tool overrides may need both tools added there too.
4. Add a system instruction that calls `transfer_terminal_file_to_chat` for final files created on Open Terminal, then calls `display_file` with the returned `display_path`.

Example instruction:

> After creating a final file on Open Terminal, call `transfer_terminal_file_to_chat` with its absolute path. If the result includes `display_path`, call `display_file` with that value. Report whether the chat attachment was saved and whether the Terminal source was deleted according to the Tool result. If the user asks to keep the Terminal original, display it without transferring it.

## Limits and storage

- One file per call.
- Maximum file size: **50 MiB**.
- Temporary chats are not supported; the current chat must be saved before the Tool can attach the file.
- The file bytes are stored in Open WebUI file storage. The chat message stores a reference to the uploaded file; exporting the chat JSON does not embed the binary file contents.
- Deleting the Terminal source frees space in that Terminal home. It does not reduce total server storage because Open WebUI stores the uploaded copy.

## Open WebUI source references

- [`get_machine_file` and `get_machine_json`](https://github.com/open-webui/open-webui/blob/v0.14.0/backend/open_webui/utils/machines/__init__.py)
- [`upload_file_handler`](https://github.com/open-webui/open-webui/blob/v0.14.0/backend/open_webui/routers/files.py)
- [Built-in `display_file` tool documentation](https://docs.openwebui.com/features/extensibility/plugin/tools/)

## Related tool

For files created by Open WebUI's browser-based Pyodide Code Interpreter, see the [Pyodide File Exporter project page](https://openwebui.com/posts/pyodide_file_exporter_9f5ccb0f).
