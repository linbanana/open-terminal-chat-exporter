"""
title: Open Terminal Chat Exporter
author: linbanana
version: 0.1.0
description: Copy a file from Open Terminal into the current chat, then remove the Terminal copy after attachment is confirmed.
"""

# Project: https://github.com/linbanana/open-terminal-chat-exporter

import io
import json
import mimetypes
import ntpath
from urllib.parse import quote

from fastapi import Request, UploadFile


class Tools:
    async def transfer_terminal_file_to_chat(
        self,
        path: str,
        __request__: Request = None,
        __user__: dict = None,
        __metadata__: dict = None,
        __chat_id__: str = None,
        __message_id__: str = None,
        __event_emitter__=None,
    ) -> str:
        """Attach one Open Terminal file to this chat, then delete its source.

        The source is deleted only after Open WebUI confirms the saved-chat
        attachment. After success or partial success with a display_path, call
        display_file to show the Open WebUI copy.

        :param path: Exact absolute path of one file on the selected Open Terminal.
        """
        path = path.strip() if isinstance(path, str) else ""
        if (
            not path
            or (not path.startswith("/") and not ntpath.isabs(path))
            or any(ord(character) < 32 for character in path)
        ):
            return json.dumps(
                {"status": "error", "message": "Provide one valid absolute file path."},
                ensure_ascii=False,
            )

        filename = path.replace("\\", "/").rsplit("/", 1)[-1]
        if not filename or filename in {".", ".."}:
            return json.dumps(
                {"status": "error", "message": "The path does not contain a valid filename."},
                ensure_ascii=False,
            )

        if __request__ is None or not isinstance(__user__, dict) or not __user__.get("id"):
            return json.dumps(
                {
                    "status": "error",
                    "message": "Open WebUI request or user context is unavailable; the Terminal source was not changed.",
                },
                ensure_ascii=False,
            )

        chat_id = __chat_id__ or (__metadata__ or {}).get("chat_id")
        if not chat_id or not __message_id__:
            return json.dumps(
                {
                    "status": "error",
                    "message": "A current chat and assistant message are required; the Terminal source was not changed.",
                },
                ensure_ascii=False,
            )

        metadata = dict(__metadata__ or {})
        metadata["chat_id"] = chat_id

        try:
            from open_webui.models.chats import Chats
            from open_webui.models.users import UserModel
            from open_webui.routers.files import upload_file_handler
            from open_webui.utils.chat_id import is_saved_chat_id
            from open_webui.utils.machines import get_machine_file, get_machine_json

            if not is_saved_chat_id(chat_id):
                return json.dumps(
                    {
                        "status": "error",
                        "message": "This is not a saved chat; the Terminal source was not changed.",
                    },
                    ensure_ascii=False,
                )

            user = UserModel(**__user__)
            max_file_size = 50 * 1024 * 1024
            content = await get_machine_file(
                __request__, user, metadata, path, max_bytes=max_file_size
            )
            content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"

            upload = UploadFile(
                file=io.BytesIO(content),
                filename=filename,
                headers={"content-type": content_type},
            )
            try:
                stored_file = await upload_file_handler(
                    __request__,
                    file=upload,
                    metadata={"source": "Open Terminal Chat Exporter"},
                    process=False,
                    user=user,
                )
            finally:
                await upload.close()

            file_id = getattr(stored_file, "id", None)
            if not file_id:
                return json.dumps(
                    {
                        "status": "error",
                        "message": "Open WebUI did not confirm file storage; the Terminal source was not deleted.",
                    },
                    ensure_ascii=False,
                )

            attachment = {
                "type": "file",
                "id": file_id,
                "url": file_id,
                "name": filename,
                "filename": filename,
                "content_type": content_type,
                "size": len(content),
            }
            chat_files = await Chats.add_message_files_by_id_and_message_id(
                chat_id,
                __message_id__,
                [attachment],
            )
            if not isinstance(chat_files, list) or not any(
                isinstance(item, dict) and item.get("id") == file_id
                for item in chat_files
            ):
                return json.dumps(
                    {
                        "status": "partial_success",
                        "file_id": file_id,
                        "message": "The file was uploaded to Open WebUI, but its chat attachment was not confirmed. The Terminal source was not deleted.",
                    },
                    ensure_ascii=False,
                )

            event_error = None
            if __event_emitter__:
                try:
                    await __event_emitter__(
                        {
                            "type": "chat:message:files",
                            "data": {"files": chat_files},
                        }
                    )
                except Exception as error:
                    event_error = type(error).__name__

            try:
                delete_result = await get_machine_json(
                    __request__,
                    user,
                    metadata,
                    f"/files/delete?path={quote(path, safe='')}",
                    method="DELETE",
                )
            except Exception as error:
                return json.dumps(
                    {
                        "status": "partial_success",
                        "file_id": file_id,
                        "display_path": file_id,
                        "source_deleted": None,
                        "message": f"The chat attachment was saved, but Terminal deletion could not be verified ({type(error).__name__}). Check the original file in Terminal.",
                        **({"display_event_error": event_error} if event_error else {}),
                    },
                    ensure_ascii=False,
                )

            if not (
                isinstance(delete_result, dict)
                and delete_result.get("type") == "file"
                and delete_result.get("path") == path
            ):
                return json.dumps(
                    {
                        "status": "partial_success",
                        "file_id": file_id,
                        "display_path": file_id,
                        "source_deleted": None,
                        "message": "The chat attachment was saved, but deletion of the Terminal source was not confirmed. Keep the attachment and check the original file in Terminal.",
                        **({"display_event_error": event_error} if event_error else {}),
                    },
                    ensure_ascii=False,
                )

            return json.dumps(
                {
                    "status": "success",
                    "file_id": file_id,
                    "display_path": file_id,
                    "filename": filename,
                    "source_deleted": True,
                    "message": "The file is attached to this chat and the Open Terminal original was deleted. Call display_file with display_path to show the saved copy.",
                    **({"display_event_error": event_error} if event_error else {}),
                },
                ensure_ascii=False,
            )
        except Exception as error:
            return json.dumps(
                {
                    "status": "error",
                    "message": f"Transfer failed ({type(error).__name__}); the Terminal source was not intentionally deleted.",
                },
                ensure_ascii=False,
            )
