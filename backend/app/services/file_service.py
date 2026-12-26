import os
import aiofiles
from fastapi import UploadFile, HTTPException
from uuid import uuid4

# Use env var if available; fall back to a local 'uploads' dir relative to CWD.
# This avoids a hardcoded absolute Windows path in production.
UPLOAD_DIR = os.environ.get("UPLOAD_DIR", os.path.join(os.path.dirname(__file__), "..", "..", "uploads"))
UPLOAD_DIR = os.path.abspath(UPLOAD_DIR)
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

class FileService:
    @staticmethod
    async def save_file(file: UploadFile) -> str:
        """Save an uploaded file. Validates PDF content-type and enforces size limit."""
        if file.content_type not in ("application/pdf", "application/octet-stream"):
            # Also accept octet-stream as some browsers send this for PDFs
            if not (file.filename or "").lower().endswith(".pdf"):
                raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

        file.file.seek(0, 2)
        size = file.file.tell()
        file.file.seek(0)

        if size > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="File size exceeds 5MB limit.")

        os.makedirs(UPLOAD_DIR, exist_ok=True)

        file_extension = os.path.splitext(file.filename)[1] if file.filename else ".pdf"
        unique_filename = f"{uuid4()}{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)

        async with aiofiles.open(file_path, 'wb') as out_file:
            content = await file.read()
            await out_file.write(content)

        return file_path

    @staticmethod
    async def upload_pdf(file: UploadFile) -> str:
        """Alias kept for compatibility. Delegates to save_file()."""
        return await FileService.save_file(file)

    @staticmethod
    def delete_file(file_path: str):
        if os.path.exists(file_path):
            os.remove(file_path)
