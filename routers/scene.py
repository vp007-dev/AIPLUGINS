from fastapi import APIRouter, HTTPException
from schemas.requests import DocumentRequest
from services.scene_service import describe_scene

router = APIRouter(prefix="/scene", tags=["Scene Description"])


@router.post("/describe", summary="Describe scene in detail")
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
