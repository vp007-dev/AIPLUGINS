import asyncio
import cv2
import numpy as np
import base64
import json
import time
from fastapi import WebSocket
from services.tracking_service import LiveTracker
from services.object_detection_service import detect_objects
from services.distance_service import estimate_distance_and_risk
from services.environment_ocr_service import extract_environment_text
from services.navigation_scene_service import analyze_navigation_scene

async def process_live_stream(websocket: WebSocket):
    """
    Handles a continuous live video stream from a WebSocket connection.
    Drops intermediate frames to keep latency extremely low.
    """
    await websocket.accept()
    
    tracker = LiveTracker()
    
    
    last_slow_process_time = 0
    SLOW_PROCESS_INTERVAL = 3.0 
    
    last_distances = []
    last_risk_level = "safe"
    last_scene_desc = "Initializing scene understanding..."
    last_nav_guidance = "Please wait..."
    
    
    
    
    temp_frame_path = "uploads/live_temp.jpg"

    try:
        while True:
            
            
            message = await websocket.receive_text()
            
            
            while True:
                try:
                    
                    next_message = websocket.receive_text()
                    
                    message = await asyncio.wait_for(next_message, timeout=0.001)
                except asyncio.TimeoutError:
                    break
                except Exception:
                    break

            
            try:
                
                data = json.loads(message)
                frame_b64 = data.get("frame", "")
                
                
                if "," in frame_b64:
                    frame_b64 = frame_b64.split(",")[1]
                    
                frame_bytes = base64.b64decode(frame_b64)
                np_arr = np.frombuffer(frame_bytes, np.uint8)
                frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
                
                if frame is None:
                    continue
                    
                cv2.imwrite(temp_frame_path, frame)
                
            except Exception as e:
                print(f"Error parsing websocket frame: {e}")
                continue
                
            
            
            detections = await asyncio.to_thread(detect_objects, temp_frame_path)
            
            
            tracked_objects = tracker.update(detections)
            
            
            for i in range(len(tracked_objects)):
                if i < len(detections) and "bbox" in detections[i]:
                    tracked_objects[i]["bbox"] = detections[i]["bbox"]
            
            
            current_time = time.time()
            if current_time - last_slow_process_time > SLOW_PROCESS_INTERVAL:
                last_slow_process_time = current_time
                
                
                async def _run_slow_models(frame_path, current_detections):
                    nonlocal last_distances, last_risk_level, last_scene_desc, last_nav_guidance
                    try:
                        
                        dist, risk = await asyncio.to_thread(estimate_distance_and_risk, current_detections, frame_path)
                        scene, nav = await asyncio.to_thread(analyze_navigation_scene, frame_path, risk)
                        
                        last_distances = dist
                        last_risk_level = risk
                        last_scene_desc = scene
                        last_nav_guidance = nav
                    except Exception as e:
                        print(f"Background task failed: {e}")

                
                asyncio.create_task(_run_slow_models(temp_frame_path, detections))
                
            
            
            
            for idx, obj in enumerate(tracked_objects):
                bbox = obj.get("bbox")
                if not bbox or len(bbox) != 4:
                    continue
                    
                x1, y1, x2, y2 = bbox
                label = obj.get("object", "Unknown")
                track_id = obj.get("track_id", "?")
                
                
                distance_str = "?"
                risk = "safe"
                if idx < len(last_distances):
                    distance_str = last_distances[idx].get("distance", "?")
                    risk = last_distances[idx].get("risk", "safe")
                
                color = (0, 255, 0)
                if risk == "warning": color = (0, 255, 255)
                elif risk == "danger": color = (0, 165, 255)
                elif risk == "critical": color = (0, 0, 255)

                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                cv2.putText(frame, f"[{track_id}] {label} {distance_str}", (x1, max(15, y1 - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            
            
            cv2.putText(frame, f"Guidance: {last_nav_guidance}", (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(frame, f"Risk: {last_risk_level.upper()}", (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255) if last_risk_level == "critical" else (0, 255, 0), 2)

            
            _, buffer = cv2.imencode('.jpg', frame)
            out_b64 = base64.b64encode(buffer).decode('utf-8')
            
            response_payload = {
                "annotated_frame": f"data:image/jpeg;base64,{out_b64}",
                "scene_description": last_scene_desc,
                "navigation_guidance": last_nav_guidance,
                "risk_level": last_risk_level
            }
            
            await websocket.send_text(json.dumps(response_payload))
            
    except Exception as e:
        print(f"WebSocket Connection Closed: {e}")
    finally:
        try:
            await websocket.close()
        except Exception:
            pass
