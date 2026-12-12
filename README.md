
# Open Terminal Chat Exporter

![Open WebUI](https://img.shields.io/badge/Open%20WebUI-v0.14.0-blue)
![Production Tested](https://img.shields.io/badge/Production%20Tested-Passed-brightgreen)
![Backend](https://img.shields.io/badge/Backend-Open%20Terminal-orange)

An Open WebUI Tool that transfers files from Open Terminal directly into the current saved chat, making generated files available as chat attachments.

The original Terminal file is removed only after the chat attachment has been successfully confirmed.

**Successfully tested and validated in a production Open WebUI environment.**

**Open WebUI project page:** [Open Terminal Chat Exporter](https://openwebui.com/posts/open_terminal_chat_exporter_16af27d3) · **GitHub:** [linbanana/open-terminal-chat-exporter](https://github.com/linbanana/open-terminal-chat-exporter)

## Features

- Transfer files from Open Terminal directly into Open WebUI chats.
- Preserve generated files as saved chat attachments.
- Automatically clean up Terminal files after successful transfer.
- Prevent accidental source file deletion when attachment confirmation fails.
- Store exported files without RAG indexing.
- Support the built-in `display_file` tool.
- No additional Python packages required.
- No Open WebUI frontend modifications required.

## How it works

1. Retrieve the requested file through the authorized connection to the selected Open Terminal machine.
2. Upload the file to Open WebUI with `process=False` to prevent RAG indexing.
3. Associate the uploaded file with the current assistant message.
4. Verify that the attachment has been saved successfully before removing the original Terminal file.
5. Return the uploaded file ID as `display_path` for use with `display_file`.

If attachment verification fails, the original file remains in Open Terminal. If source deletion cannot be confirmed, the Tool reports partial success.

The binary file is stored in Open WebUI file storage. The saved chat contains a reference to that file rather than embedding its binary contents in the exported chat JSON.

## Requirements

- Open WebUI with Open Terminal configured.
- A selected Open Terminal machine with machine tools enabled.
- A saved chat containing a current assistant message.
- Open WebUI backend helpers `get_machine_file` and `get_machine_json`.
- The built-in `display_file` tool for inline file presentation.

Temporary chats are not supported.

## Compatibility

| Component | Status |
| --- | --- |
| Open WebUI v0.14.0 | Supported |
| Production environment | Successfully tested |
| Open Terminal | Required |
| Additional Python packages | Not required |
| Frontend modifications | Not required |
| Temporary chats | Not supported |

The implementation uses internal Open WebUI APIs reviewed against v0.14.0. Compatibility with other versions may depend on changes to these APIs.

## Installation

1. Navigate to **Workspace → Tools** in Open WebUI.
2. Create a new Tool.
3. Copy the contents of [`tool.py`](tool.py) into the Tool editor.
4. Save the Tool.
5. Enable `transfer_terminal_file_to_chat` and the built-in `display_file` for the models that require file exporting.
6. Configure the recommended system prompt below.

You can configure these tools through **Model Defaults**. Existing custom models with individual tool overrides may require separate configuration.

The Tool relies on Open WebUI's existing FastAPI and file-upload functionality.

## Recommended System Prompt

> After generating a final file using Open Terminal, call `transfer_terminal_file_to_chat` with the absolute file path.
>
> If the Tool returns a `display_path`, call `display_file` using that value.
>
> Check the Tool result before reporting whether the file was successfully attached to the chat and whether the original Terminal file was deleted.
>
> If the user requests that the original Terminal file be preserved, display the file without transferring it.

## Usage

Ask the model to generate a file using Open Terminal.

Example:

> Create a PowerPoint presentation and attach the completed file to this chat so I can download it.

The model should:

1. Generate the requested file in Open Terminal.
2. Call `transfer_terminal_file_to_chat` with the absolute file path.
3. Check the transfer result.
4. Call `display_file` with the returned `display_path`.
5. Present the file to the user.

## Limits and Security

- Each call transfers a single file.
- An absolute file path is required.
- Maximum supported file size: **50 MiB**.
- File access is limited to what the current user can access through the selected Open Terminal machine.
- Source deletion occurs only after successful chat attachment verification.
- If attachment verification fails, the original file is preserved.
- If deletion cannot be verified, check the source file manually.
- Removing the Terminal copy releases storage within the Terminal environment, but the uploaded copy continues to occupy Open WebUI storage.
- Exported files are not indexed into RAG.

## Validation Status

The implementation has been reviewed against the Open WebUI v0.14.0 source APIs.

Live runtime integration has been successfully tested and validated in a production Open WebUI environment.

Compatibility with other Open WebUI versions has not been fully verified.

## Related Tool

For files generated using Open WebUI's browser-based Pyodide Code Interpreter, see:

- [Pyodide File Exporter — Open WebUI Community](https://openwebui.com/posts/pyodide_file_exporter_9f5ccb0f)
- [Pyodide File Exporter — GitHub](https://github.com/linbanana/open-webui-pyodide-file-exporter)

## Open WebUI Source References

- [`get_machine_file` and `get_machine_json`](https://github.com/open-webui/open-webui/blob/v0.14.0/backend/open_webui/utils/machines/__init__.py)
- [`upload_file_handler`](https://github.com/open-webui/open-webui/blob/v0.14.0/backend/open_webui/routers/files.py)
- [Built-in Tool Documentation](https://docs.openwebui.com/features/extensibility/plugin/tools/)

## Feedback and Contributions

Bug reports, suggestions, and contributions are welcome.

If you find this Tool useful, consider giving the repository a star or sharing it with the Open WebUI community.

This is an independent community Tool and is not an official Open WebUI component.
