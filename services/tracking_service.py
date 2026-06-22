import random
import logging

try:
    import supervision as sv
    import numpy as np

    SUPERVISION_AVAILABLE = True
except Exception as e:
    logging.warning(f"Supervision not available: {e}")
    SUPERVISION_AVAILABLE = False


class LiveTracker:
    def __init__(self):
        if SUPERVISION_AVAILABLE:
            self.tracker = sv.ByteTrack()
        else:
            self.tracker = None
            self.mock_id_counter = 0

    def update(self, detections: list):
        """
        Updates the tracker with new detections and returns tracked objects.
        Requires detections to have 'bbox' and 'confidence'.
        """
        tracked_objects = []

        if not SUPERVISION_AVAILABLE or not self.tracker:

            for i, det in enumerate(detections):
                self.mock_id_counter += 1
                tracked_objects.append(
                    {
                        "track_id": self.mock_id_counter,
                        "object": det.get("object"),
                        "bbox": det.get("bbox"),
                        "confidence": det.get("confidence"),
                    }
                )
            return tracked_objects

        valid_detections = [
            d for d in detections if "bbox" in d and len(d["bbox"]) == 4
        ]

        if not valid_detections:
            return []

        xyxy = np.array([d["bbox"] for d in valid_detections])
        confidence = np.array([d.get("confidence", 1.0) for d in valid_detections])

        class_names = [d.get("object", "unknown") for d in valid_detections]
        class_id_map = {name: i for i, name in enumerate(set(class_names))}
        class_id = np.array([class_id_map[name] for name in class_names])

        sv_detections = sv.Detections(
            xyxy=xyxy, confidence=confidence, class_id=class_id
        )

        tracked_sv_detections = self.tracker.update_with_detections(sv_detections)

        for i in range(len(tracked_sv_detections)):

            t_xyxy = tracked_sv_detections.xyxy[i].tolist()
            t_tracker_id = (
                int(tracked_sv_detections.tracker_id[i])
                if tracked_sv_detections.tracker_id is not None
                else random.randint(100, 999)
            )
            t_class_id = int(tracked_sv_detections.class_id[i])

            t_class_name = "unknown"
            for name, cid in class_id_map.items():
                if cid == t_class_id:
                    t_class_name = name
                    break

            tracked_objects.append(
                {
                    "track_id": t_tracker_id,
                    "object": t_class_name,
                    "bbox": [int(x) for x in t_xyxy],
                    "confidence": (
                        round(float(tracked_sv_detections.confidence[i]), 2)
                        if tracked_sv_detections.confidence is not None
                        else 1.0
                    ),
                }
            )

        return tracked_objects


def track_objects(detections: list):
    """
    Stateless version for single frames. Uses a throwaway tracker.
    """
    tracker = LiveTracker()
    return tracker.update(detections)
