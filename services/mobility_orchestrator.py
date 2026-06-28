from services.object_detection_service import detect_objects
from services.tracking_service import track_objects
from services.distance_service import estimate_distance_and_risk
from services.environment_ocr_service import extract_environment_text
from services.navigation_scene_service import analyze_navigation_scene
from services.road_detection_service import detect_road_boundaries, assess_pavement_risk
import cv2
import os
import requests
import numpy as np


def annotate_image(image_path: str, tracked_objects: list, distances: list, boundaries: dict = None):
    """
    Draws bounding boxes, labels, and distances on the image.
    Saves the image to the 'uploads' directory and returns the path.
    """
    try:
        if image_path.startswith("http://") or image_path.startswith("https://"):
            resp = requests.get(image_path)
            image_array = np.asarray(bytearray(resp.content), dtype=np.uint8)
            img = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
        else:
            img = cv2.imread(image_path)

        if img is None:
            return None

        if boundaries:
            overlay = boundaries.get("overlay")
            if overlay is not None:
                cv2.addWeighted(overlay, 0.4, img, 1.0, 0, img)

        for idx, obj in enumerate(tracked_objects):
            bbox = obj.get("bbox")
            if not bbox or len(bbox) != 4:
                continue

            x1, y1, x2, y2 = bbox
            label = obj.get("object", "Unknown")
            track_id = obj.get("track_id", "?")
            distance = distances[idx].get("distance", "?")
            risk = distances[idx].get("risk", "safe")

            color = (0, 255, 0)
            if risk == "warning":
                color = (0, 255, 255)
            elif risk == "danger":
                color = (0, 165, 255)
            elif risk == "critical":
                color = (0, 0, 255)

            cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)

            text = f"[{track_id}] {label} {distance}"
            cv2.putText(
                img,
                text,
                (x1, max(15, y1 - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2,
            )

        os.makedirs("uploads", exist_ok=True)
        annotated_path = os.path.join("uploads", "annotated_frame.jpg")
        cv2.imwrite(annotated_path, img)
        return annotated_path
    except Exception as e:
        print(f"Error annotating image: {e}")
        return None


def process_mobility_frame(image_path: str):
    """
    Orchestrates the Smart Mobility & Navigation pipeline.
    """

    detections = detect_objects(image_path)

    tracked_objects = track_objects(detections)

    for i in range(len(tracked_objects)):
        if "bbox" in detections[i]:
            tracked_objects[i]["bbox"] = detections[i]["bbox"]

    distances, risk_level, fast_nav_guidance = estimate_distance_and_risk(detections, image_path)
    
    boundaries = detect_road_boundaries(image_path)
    pave_guidance, pave_risk = assess_pavement_risk(boundaries)

    if pave_risk == "critical" or (pave_risk == "warning" and risk_level == "safe"):
        risk_level = pave_risk

    signboards, texts = extract_environment_text(image_path)

    scene_description, navigation_guidance = analyze_navigation_scene(
        image_path, risk_level
    )
    
    combined_nav_guidance = f"{fast_nav_guidance} | {navigation_guidance} | {pave_guidance}"

    annotated_image_path = annotate_image(image_path, tracked_objects, distances, boundaries)

    return {
        "annotated_image_url": annotated_image_path,
        "objects": tracked_objects,
        "distances": distances,
        "signboards": signboards,
        "text": texts,
        "scene_description": scene_description,
        "navigation_guidance": combined_nav_guidance,
        "risk_level": risk_level,
    }
