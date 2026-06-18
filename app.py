from fastapi import FastAPI, HTTPException, APIRouter, WebSocket
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from services.document_router import process_document
from services.classifier_service import classify_document
from services.table_service import extract_table
from services.extractor_service import extract_entities
from services.workflow_service import extract_workflow
from services.formula_service import extract_formula
from services.form_service import extract_form
from services.scene_service import describe_scene
from services.mobility_orchestrator import process_mobility_frame
from services.live_orchestrator import process_live_stream
import os
import uvicorn

app = FastAPI(
    title="AI Document Intelligence Plugin",
    description="Advanced OCR and document understanding system",
    version="1.0.0"
)


os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

ocr_router = APIRouter(prefix="/ocr", tags=["OCR & Document Intelligence"])
scene_router = APIRouter(prefix="/scene", tags=["Scene Description"])
mobility_router = APIRouter(prefix="/mobility", tags=["Smart Mobility & Navigation"])

class DocumentRequest(BaseModel):
    image_url: str

@ocr_router.post("/process", summary="Smart process document")
async def process_document_endpoint(request: DocumentRequest):
    try:
        result = process_document(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@ocr_router.post("/classify", summary="Classify document type")
async def classify_document_endpoint(request: DocumentRequest):
    try:
        result = classify_document(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@ocr_router.post("/extract/entities", summary="Extract entities")
async def extract_entities_endpoint(request: DocumentRequest):
    try:
        result = extract_entities(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@ocr_router.post("/extract/table", summary="Extract tables")
async def extract_table_endpoint(request: DocumentRequest):
    try:
        result = extract_table(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@ocr_router.post("/extract/form", summary="Extract form fields")
async def extract_form_endpoint(request: DocumentRequest):
    try:
        result = extract_form(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@ocr_router.post("/extract/workflow", summary="Extract workflow structures")
async def extract_workflow_endpoint(request: DocumentRequest):
    try:
        result = extract_workflow(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@ocr_router.post("/extract/formula", summary="Extract mathematical formulas")
async def extract_formula_endpoint(request: DocumentRequest):
    try:
        result = extract_formula(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@scene_router.post("/describe", summary="Describe scene in detail")
async def extract_scene_endpoint(request: DocumentRequest):
    """
    Analyzes an image and provides a highly detailed, structured description of the scene.
    Supports very complex images.
    """
    try:
        result = describe_scene(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

app.include_router(ocr_router)
app.include_router(scene_router)

@mobility_router.post("/analyze-frame", summary="Analyze environment frame")
async def analyze_frame_endpoint(request: DocumentRequest):
    """
    Analyzes a camera frame for Smart Mobility & Navigation.
    Provides object detection, distance estimation, collision prediction, OCR, and scene understanding.
    """
    try:
        result = process_mobility_frame(request.image_url)
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@mobility_router.websocket("/stream")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time live video streaming and detection.
    Client sends base64 JPEG frames, server returns annotated base64 frames and alerts.
    """
    await process_live_stream(websocket)

app.include_router(mobility_router)

@app.get("/", tags=["Health"])
async def root():
    return {"message": "Welcome to AI Document Intelligence Plugin API"}

if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)