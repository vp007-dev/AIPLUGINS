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
from services.road_detection_service import detect_road_boundaries, assess_pavement_risk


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

            except Exception as e:
                print(f"Error parsing websocket frame: {e}")
                continue

            raw_detections = await asyncio.to_thread(detect_objects, frame)

            frame_h = frame.shape[0]
            detections = []
            for det in raw_detections:
                x1, y1, x2, y2 = det.get("bbox", [0, 0, 0, 0])
                if y1 > frame_h * 0.55 and y2 > frame_h * 0.90:
                    continue
                detections.append(det)

            tracked_objects = tracker.update(detections)

            for i in range(len(tracked_objects)):
                if i < len(detections) and "bbox" in detections[i]:
                    tracked_objects[i]["bbox"] = detections[i]["bbox"]

            current_distances, current_risk_level, fast_nav_guidance = (
                estimate_distance_and_risk(detections, "", frame_width=frame.shape[1])
            )
            
            boundaries = detect_road_boundaries(frame)
            pave_guidance, pave_risk = assess_pavement_risk(boundaries)
            
            overlay = boundaries.get("overlay")
            if overlay is not None:
                cv2.addWeighted(overlay, 0.4, frame, 1.0, 0, frame)
                
            if pave_risk == "critical" or (pave_risk == "warning" and current_risk_level == "safe"):
                current_risk_level = pave_risk
                
            combined_guidance = f"{fast_nav_guidance} | {pave_guidance}"

            last_distances = current_distances
            last_risk_level = current_risk_level
            last_nav_guidance = combined_guidance

            current_time = time.time()
            if current_time - last_slow_process_time > SLOW_PROCESS_INTERVAL:
                last_slow_process_time = current_time

                cv2.imwrite(temp_frame_path, frame)

                async def _run_slow_models(frame_path, risk):
                    nonlocal last_scene_desc
                    try:
                        scene, _ = await asyncio.to_thread(
                            analyze_navigation_scene, frame_path, risk
                        )
                        last_scene_desc = scene
                    except Exception as e:
                        print(f"Background task failed: {e}")

                asyncio.create_task(
                    _run_slow_models(temp_frame_path, current_risk_level)
                )

            for idx, obj in enumerate(tracked_objects):
                bbox = obj.get("bbox")
                if not bbox or len(bbox) != 4:
                    continue

                x1, y1, x2, y2 = bbox
                label = obj.get("object", "Unknown")
                track_id = obj.get("track_id", "?")

                distance_str = "?"
                risk = "safe"
                if idx < len(current_distances):
                    distance_str = current_distances[idx].get("distance", "?")
                    risk = current_distances[idx].get("risk", "safe")

                color = (0, 255, 0)
                if risk == "warning":
                    color = (0, 255, 255)
                elif risk == "danger":
                    color = (0, 165, 255)
                elif risk == "critical":
                    color = (0, 0, 255)

                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                cv2.putText(
                    frame,
                    f"[{track_id}] {label} {distance_str}",
                    (x1, max(15, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    color,
                    2,
                )

            cv2.putText(
                frame,
                f"Guidance: {last_nav_guidance}",
                (20, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2,
            )
            cv2.putText(
                frame,
                f"Risk: {last_risk_level.upper()}",
                (20, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255) if last_risk_level == "critical" else (0, 255, 0),
                2,
            )

            _, buffer = cv2.imencode(".jpg", frame)
            out_b64 = base64.b64encode(buffer).decode("utf-8")

            response_payload = {
                "annotated_frame": f"data:image/jpeg;base64,{out_b64}",
                "scene_description": last_scene_desc,
                "navigation_guidance": last_nav_guidance,
                "risk_level": last_risk_level,
            }

            await websocket.send_text(json.dumps(response_payload))

    except Exception as e:
        print(f"WebSocket Connection Closed: {e}")
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


async def stream_local_video(video_path: str):
    """
    Generator that reads a local video frame-by-frame, processes it live, and yields MJPEG frames.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"Error opening video stream or file at {video_path}")
        return

    tracker = LiveTracker()
    last_slow_process_time = 0
    SLOW_PROCESS_INTERVAL = 3.0

    last_distances = []
    last_risk_level = "safe"
    last_scene_desc = "Initializing scene understanding..."
    last_nav_guidance = "Please wait..."

    frame_count = 0
    tracked_objects = []
    current_distances = []

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1
        temp_frame_path = "uploads/video_temp.jpg"

        if frame_count % 3 == 0 or frame_count == 1:
            raw_detections = await asyncio.to_thread(detect_objects, frame)

            frame_h = frame.shape[0]
            detections = []
            for det in raw_detections:
                x1, y1, x2, y2 = det.get("bbox", [0, 0, 0, 0])
                if y1 > frame_h * 0.55 and y2 > frame_h * 0.90:
                    continue
                detections.append(det)

            tracked_objects = tracker.update(detections)

            for i in range(len(tracked_objects)):
                if i < len(detections) and "bbox" in detections[i]:
                    tracked_objects[i]["bbox"] = detections[i]["bbox"]

            current_distances, current_risk_level, fast_nav_guidance = (
                estimate_distance_and_risk(detections, "", frame_width=frame.shape[1])
            )
            
            boundaries = detect_road_boundaries(frame)
            pave_guidance, pave_risk = assess_pavement_risk(boundaries)
            
            overlay = boundaries.get("overlay")
            if overlay is not None:
                cv2.addWeighted(overlay, 0.4, frame, 1.0, 0, frame)
                
            if pave_risk == "critical" or (pave_risk == "warning" and current_risk_level == "safe"):
                current_risk_level = pave_risk
                
            combined_guidance = f"{fast_nav_guidance} | {pave_guidance}"

            last_distances = current_distances
            last_risk_level = current_risk_level
            last_nav_guidance = combined_guidance

        current_time = time.time()
        if current_time - last_slow_process_time > SLOW_PROCESS_INTERVAL:
            last_slow_process_time = current_time
            cv2.imwrite(temp_frame_path, frame)

            async def _run_slow_models(frame_path, risk):
                nonlocal last_scene_desc
                try:
                    scene, _ = await asyncio.to_thread(
                        analyze_navigation_scene, frame_path, risk
                    )
                    last_scene_desc = scene
                except Exception as e:
                    pass

            asyncio.create_task(_run_slow_models(temp_frame_path, current_risk_level))

        for idx, obj in enumerate(tracked_objects):
            bbox = obj.get("bbox")
            if not bbox or len(bbox) != 4:
                continue
            x1, y1, x2, y2 = bbox
            label = obj.get("object", "Unknown")
            track_id = obj.get("track_id", "?")

            distance_str = "?"
            risk = "safe"
            if idx < len(current_distances):
                distance_str = current_distances[idx].get("distance", "?")
                risk = current_distances[idx].get("risk", "safe")

            color = (0, 255, 0)
            if risk == "warning":
                color = (0, 255, 255)
            elif risk == "danger":
                color = (0, 165, 255)
            elif risk == "critical":
                color = (0, 0, 255)

            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(
                frame,
                f"[{track_id}] {label} {distance_str}",
                (x1, max(15, y1 - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2,
            )

        cv2.putText(
            frame,
            f"Guidance: {last_nav_guidance}",
            (20, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2,
        )
        cv2.putText(
            frame,
            f"Risk: {last_risk_level.upper()}",
            (20, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 0, 255) if last_risk_level == "critical" else (0, 255, 0),
            2,
        )

        _, buffer = cv2.imencode(".jpg", frame)
        frame_bytes = buffer.tobytes()

        yield (
            b"--frame\r\n" b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
        )

        await asyncio.sleep(0.01)

    cap.release()
