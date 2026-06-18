import random
import logging
from PIL import Image
import requests
import io
import torch

try:
    from transformers import pipeline
    
    depth_estimator = pipeline(task="depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf")
    DEPTH_MODEL_AVAILABLE = True
except Exception as e:
    logging.warning(f"Depth Anything V2 not available: {e}")
    DEPTH_MODEL_AVAILABLE = False


def estimate_distance_and_risk(detections: list, image_path: str):
    """
    Estimates the distance of detected objects and assesses the risk level.
    Uses Depth Anything V2 to generate a relative depth map, then assigns distance heuristically.
    """
    distance_assessments = []
    overall_risk = "safe"
    risk_priority = {"safe": 0, "warning": 1, "danger": 2, "critical": 3}
    
    
    depth_map = None
    if DEPTH_MODEL_AVAILABLE:
        try:
            
            if image_path.startswith('http://') or image_path.startswith('https://'):
                response = requests.get(image_path)
                image = Image.open(io.BytesIO(response.content)).convert('RGB')
            else:
                image = Image.open(image_path).convert('RGB')
            
            predictions = depth_estimator(image)
            
            depth_tensor = predictions["predicted_depth"]
            
            mean_relative_depth = float(depth_tensor.mean())
        except Exception as e:
            logging.error(f"Depth estimation failed: {e}")
            depth_map = None

    for det in detections:
        distance = 2.0 
        
        if DEPTH_MODEL_AVAILABLE and depth_tensor is not None and 'bbox' in det:
            bbox = det['bbox']
            
            x1, y1, x2, y2 = bbox
            
            
            
            dt_2d = depth_tensor.squeeze()
            
            
            h, w = dt_2d.shape
            x1 = max(0, min(x1, w-1))
            x2 = max(0, min(x2, w-1))
            y1 = max(0, min(y1, h-1))
            y2 = max(0, min(y2, h-1))
            
            if x2 > x1 and y2 > y1:
                
                obj_depth_region = dt_2d[y1:y2, x1:x2]
                obj_mean_depth = float(obj_depth_region.mean())
                
                
                
                
                
                
                distance = round(max(0.3, 20.0 / (obj_mean_depth + 1.0)), 1)
            else:
                distance = round(random.uniform(1.0, 5.0), 1)
        elif 'bbox' not in det:
            
            distance = round(random.uniform(0.5, 5.0), 1)
        
        
        distance = max(0.2, distance)
        
        
        ttc = round(distance / 1.2, 1) 
        
        
        risk = "safe"
        if ttc < 1.0 or distance < 1.0:
            risk = "critical"
        elif distance < 2.0:
            risk = "danger"
        elif distance < 3.0:
            risk = "warning"
            
        if risk_priority[risk] > risk_priority[overall_risk]:
            overall_risk = risk
            
        distance_assessments.append({
            "object": det.get("object"),
            "distance": f"{distance}m",
            "ttc": f"{ttc}s",
            "risk": risk
        })
        
    return distance_assessments, overall_risk
