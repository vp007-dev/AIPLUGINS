from fastapi import APIRouter, HTTPException
from schemas.requests import DocumentRequest
from services.document_router import process_document
from services.classifier_service import classify_document
from services.table_service import extract_table
from services.extractor_service import extract_entities
from services.workflow_service import extract_workflow
from services.formula_service import extract_formula
from services.form_service import extract_form

router = APIRouter(prefix="/ocr", tags=["OCR & Document Intelligence"])


@router.post("/process", summary="Smart process document")
async def process_document_endpoint(request: DocumentRequest):
    try:
        result = process_document(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/classify", summary="Classify document type")
async def classify_document_endpoint(request: DocumentRequest):
    try:
        result = classify_document(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/extract/entities", summary="Extract entities")
async def extract_entities_endpoint(request: DocumentRequest):
    try:
        result = extract_entities(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/extract/table", summary="Extract tables")
async def extract_table_endpoint(request: DocumentRequest):
    try:
        result = extract_table(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/extract/form", summary="Extract form fields")
async def extract_form_endpoint(request: DocumentRequest):
    try:
        result = extract_form(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/extract/workflow", summary="Extract workflow structures")
async def extract_workflow_endpoint(request: DocumentRequest):
    try:
        result = extract_workflow(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/extract/formula", summary="Extract mathematical formulas")
async def extract_formula_endpoint(request: DocumentRequest):
    try:
        result = extract_formula(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
