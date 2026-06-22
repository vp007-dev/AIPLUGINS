from fastapi import APIRouter, HTTPException, WebSocket
from schemas.requests import DocumentRequest
from services.mobility_orchestrator import process_mobility_frame
from services.live_orchestrator import process_live_stream

router = APIRouter(prefix="/mobility", tags=["Smart Mobility & Navigation"])


@router.post("/analyze-frame", summary="Analyze environment frame")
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


@router.websocket("/stream")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time live video streaming and detection.
    Client sends base64 JPEG frames, server returns annotated base64 frames and alerts.
    """
    await process_live_stream(websocket)


from fastapi.responses import StreamingResponse
import os


@router.get("/stream-video", summary="Stream a local video live")
async def stream_video_endpoint(video_path: str):
    """
    HTTP GET endpoint that takes a local absolute video path and streams the processed frames live.
    Example: /mobility/stream-video?video_path=C:/Users/videos/wheelchair_pov.mp4
    """
    if not os.path.exists(video_path):
        raise HTTPException(status_code=404, detail="Video file not found.")

    from services.live_orchestrator import stream_local_video

    return StreamingResponse(
        stream_local_video(video_path),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )
