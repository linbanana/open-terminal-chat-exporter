"""
title: Open Terminal Chat Exporter
author: linbanana
version: 0.3.0
description: Save a file from Open Terminal, link it to the current chat for sharing, and return a display path without a separate download link.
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
    ) -> str:
        """Save one Open Terminal file and link it to this chat, then delete its source.

        This stores the file and creates a chat-file access link without adding
        a message attachment card or separate download link. The source is deleted
        only after Open WebUI confirms both file storage and the chat link. After
        success or partial success with a display_path, call display_file to show
        the saved copy.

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

        file_id = None
        chat_link_saved = None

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

            def export_result(status: str, message: str, **extra) -> str:
                result = {
                    "status": status,
                    "file_id": file_id,
                    "display_path": file_id,
                    "filename": filename,
                    "chat_link_saved": chat_link_saved,
                    "message": message,
                    **extra,
                }
                return json.dumps(result, ensure_ascii=False)

            try:
                chat_file_records = await Chats.insert_chat_files(
                    chat_id,
                    __message_id__,
                    [file_id],
                    __user__["id"],
                )
            except Exception as error:
                return export_result(
                    "partial_success",
                    f"The file was uploaded, but its chat access link could not be confirmed ({type(error).__name__}). The Terminal source was not deleted; check the original file in Terminal.",
                    source_deleted=False,
                )

            if not isinstance(chat_file_records, list) or not any(
                (
                    item.get("file_id")
                    if isinstance(item, dict)
                    else getattr(item, "file_id", None)
                )
                == file_id
                for item in chat_file_records
            ):
                chat_link_saved = False
                return export_result(
                    "partial_success",
                    "The file was uploaded, but Open WebUI did not confirm its chat access link. The Terminal source was not deleted; check the original file in Terminal.",
                    source_deleted=False,
                )

            chat_link_saved = True
            try:
                delete_result = await get_machine_json(
                    __request__,
                    user,
                    metadata,
                    f"/files/delete?path={quote(path, safe='')}",
                    method="DELETE",
                )
            except Exception as error:
                return export_result(
                    "partial_success",
                    f"The file is saved and linked to this chat, but Terminal deletion could not be verified ({type(error).__name__}). Check the original file in Terminal.",
                    source_deleted=None,
                )

            if not (
                isinstance(delete_result, dict)
                and delete_result.get("type") == "file"
                and delete_result.get("path") == path
            ):
                return export_result(
                    "partial_success",
                    "The file is saved and linked to this chat, but deletion of the Terminal source was not confirmed. Keep the chat copy and check the original file in Terminal.",
                    source_deleted=None,
                )

            return export_result(
                "success",
                "The file is saved and linked to this chat. The Open Terminal original was deleted. Call display_file with display_path to show the saved copy.",
                source_deleted=True,
            )
        except Exception as error:
            if file_id:
                return json.dumps(
                    {
                        "status": "partial_success",
                        "file_id": file_id,
                        "display_path": file_id,
                        "filename": filename,
                        "chat_link_saved": chat_link_saved,
                        "source_deleted": None,
                        "message": f"The file was uploaded, but transfer could not be fully confirmed ({type(error).__name__}). Check the Terminal original before removing it.",
                    },
                    ensure_ascii=False,
                )
            return json.dumps(
                {
                    "status": "error",
                    "message": f"Transfer failed ({type(error).__name__}); the Terminal source was not intentionally deleted.",
                },
                ensure_ascii=False,
            )
