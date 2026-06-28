import cv2
import numpy as np
import logging
import torch
from PIL import Image

SEGMENTER_AVAILABLE = False
try:
    from transformers import pipeline
    device = 0 if torch.cuda.is_available() else -1
    segmenter = pipeline("image-segmentation", model="nvidia/segformer-b0-finetuned-cityscapes-512-1024", device=device)
    SEGMENTER_AVAILABLE = True
except Exception as e:
    logging.warning(f"Segformer not available: {e}")

def detect_road_boundaries(image_input):
    """
    Detects pavements and roads using Segformer Semantic Segmentation.
    Returns a dictionary containing the overlay mask, and risk zones.
    """
    if isinstance(image_input, str):
        if image_input.startswith("http://") or image_input.startswith("https://"):
            import requests
            resp = requests.get(image_input)
            image_array = np.asarray(bytearray(resp.content), dtype=np.uint8)
            frame = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
        else:
            frame = cv2.imread(image_input)
    else:
        frame = image_input

    if frame is None or not SEGMENTER_AVAILABLE:
        # Fallback empty values if model isn't available
        return {"overlay": None, "guidance": "Segformer unavailable", "risk": "safe"}

    height, width = frame.shape[:2]
    
    # Convert cv2 frame (BGR) to PIL Image (RGB) for transformers
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    pil_image = Image.fromarray(rgb_frame)

    try:
        results = segmenter(pil_image)
    except Exception as e:
        logging.error(f"Segmentation failed: {e}")
        return {"overlay": None, "guidance": "Segmentation failed", "risk": "safe"}

    # We want to find the 'road' mask and 'sidewalk' mask
    overlay = np.zeros((height, width, 3), dtype=np.uint8)
    road_mask_np = np.zeros((height, width), dtype=np.uint8)
    sidewalk_mask_np = np.zeros((height, width), dtype=np.uint8)

    for res in results:
        label = res.get('label')
        mask_pil = res.get('mask')
        
        # Resize mask to match frame if needed
        if mask_pil.size != (width, height):
            mask_pil = mask_pil.resize((width, height), Image.NEAREST)
            
        mask_np = np.array(mask_pil)
        
        if label == 'road':
            overlay[mask_np > 0] = [0, 255, 0] # Green road in BGR
            road_mask_np = mask_np
        elif label == 'sidewalk':
            overlay[mask_np > 0] = [0, 0, 255] # Red sidewalk in BGR
            sidewalk_mask_np = mask_np

    # Assess Risk based on sidewalk mask proximity to the bottom center (user's position)
    center_x = width // 2
    bottom_y = int(height * 0.95)
    
    guidance = "Centered on road"
    risk = "safe"
    
    # Check a small ROI at the bottom center
    roi_width = int(width * 0.25)
    roi_height = int(height * 0.15)
    roi_x1 = max(0, center_x - roi_width // 2)
    roi_x2 = min(width, center_x + roi_width // 2)
    roi_y1 = max(0, bottom_y - roi_height)
    roi_y2 = height
    
    sidewalk_in_roi = np.sum(sidewalk_mask_np[roi_y1:roi_y2, roi_x1:roi_x2]) > 0
    
    if sidewalk_in_roi:
        guidance = "Critically close to sidewalk!"
        risk = "critical"
    else:
        # Check slightly wider ROI for warning
        warn_roi_width = int(width * 0.45)
        w_roi_x1 = max(0, center_x - warn_roi_width // 2)
        w_roi_x2 = min(width, center_x + warn_roi_width // 2)
        if np.sum(sidewalk_mask_np[roi_y1:roi_y2, w_roi_x1:w_roi_x2]) > 0:
            guidance = "Getting close to sidewalk. Be careful."
            risk = "warning"

    return {
        "overlay": overlay,
        "guidance": guidance,
        "risk": risk
    }

def assess_pavement_risk(boundaries):
    """ Backward compatibility for mobility orchestrators """
    return boundaries.get("guidance", ""), boundaries.get("risk", "safe")
