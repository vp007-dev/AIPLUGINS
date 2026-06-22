import logging

FOCAL_LENGTH = 600.0

KNOWN_WIDTHS = {
    "person": 45.0,
    "car": 180.0,
    "chair": 50.0,
    "cell phone": 8.0,
    "bottle": 8.0,
    "tv": 100.0,
    "laptop": 35.0,
    "mouse": 6.0,
    "remote": 5.0,
    "keyboard": 45.0,
    "book": 15.0,
    "cup": 8.0,
    "face": 14.3,
}
DEFAULT_KNOWN_WIDTH = 50.0


def distance_finder(focal_length, real_width, width_in_frame):
    """
    Calculates distance in meters using focal length geometry.
    """
    if width_in_frame == 0:
        return 0.0
    distance_cm = (real_width * focal_length) / width_in_frame
    return distance_cm / 100.0


def estimate_distance_and_risk(
    detections: list, image_path: str, frame_width: int = 640
):
    """
    Estimates the distance of detected objects and assesses the risk level.
    Uses focal length geometry based on bounding box width and known object widths.
    Provides fast, frame-by-frame directional guidance based on obstacle location.
    """
    distance_assessments = []
    overall_risk = "safe"
    fast_nav_guidance = "Path clear. Continue forward."
    risk_priority = {"safe": 0, "warning": 1, "danger": 2, "critical": 3}

    closest_critical_obj = None
    min_critical_dist = float("inf")

    for det in detections:
        distance = 2.0

        if "bbox" in det and len(det["bbox"]) == 4:
            x1, y1, x2, y2 = det["bbox"]

            width_in_pixels = abs(x2 - x1)

            obj_class = det.get("object", "").lower()
            real_width = KNOWN_WIDTHS.get(obj_class, DEFAULT_KNOWN_WIDTH)

            if width_in_pixels > 0:
                distance = distance_finder(FOCAL_LENGTH, real_width, width_in_pixels)
                distance = round(distance, 1)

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

        if (
            risk in ["danger", "critical"]
            and distance < min_critical_dist
            and "bbox" in det
        ):
            min_critical_dist = distance
            closest_critical_obj = det

        distance_assessments.append(
            {
                "object": det.get("object"),
                "distance": f"{distance}m",
                "ttc": f"{ttc}s",
                "risk": risk,
            }
        )

    if closest_critical_obj:
        x1, y1, x2, y2 = closest_critical_obj["bbox"]
        center_x = (x1 + x2) / 2.0
        obj_name = closest_critical_obj.get("object", "obstacle")

        if center_x < frame_width / 3.0:
            fast_nav_guidance = f"{obj_name.capitalize()} on left. Steer right."
        elif center_x > 2.0 * frame_width / 3.0:
            fast_nav_guidance = f"{obj_name.capitalize()} on right. Steer left."
        else:
            fast_nav_guidance = (
                f"{obj_name.capitalize()} ahead. Stop or navigate around."
            )

    return distance_assessments, overall_risk, fast_nav_guidance
