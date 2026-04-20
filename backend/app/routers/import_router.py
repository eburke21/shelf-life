"""Import endpoint — handles Goodreads CSV upload with preview/execute modes."""

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile

from app.auth import verify_token
from app.models.import_models import ImportPreview, ImportResult
from app.services import import_service
from app.utils.csv_parser import parse_goodreads_csv

router = APIRouter(prefix="/api/v1/books", dependencies=[Depends(verify_token)])

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB


@router.post("/import", response_model=ImportPreview | ImportResult)
async def import_books(
    file: UploadFile,
    preview: bool = Query(default=True),
) -> ImportPreview | ImportResult:
    # Validate file type
    if file.filename and not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")

    # Read and validate size
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large (max 5MB)")

    if not content.strip():
        raise HTTPException(status_code=400, detail="File is empty")

    # Parse CSV
    try:
        rows = parse_goodreads_csv(content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from None

    if not rows:
        raise HTTPException(status_code=400, detail="No importable books found in CSV")

    # Preview or execute
    if preview:
        return await import_service.preview_import(rows)
    return await import_service.execute_import(rows)
