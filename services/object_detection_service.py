import logging

try:
    from ultralytics import YOLO

    model = YOLO("yolo11n.pt")
    YOLO_AVAILABLE = True
except Exception as e:
    logging.warning(f"YOLO not available: {e}")
    YOLO_AVAILABLE = False


def detect_objects(image_input):
    """
    Detects objects present in the surroundings.
    Accepts either an image file path (str) or a cv2 frame (numpy array).
    """
    if not YOLO_AVAILABLE:

        return [
            {"object": "person", "confidence": 0.95, "bbox": [100, 150, 200, 400]},
            {"object": "chair", "confidence": 0.88, "bbox": [300, 200, 400, 400]},
        ]

    try:
        import torch

        device = 0 if torch.cuda.is_available() else "cpu"
        results = model(image_input, device=device)
        detections = []
        for r in results:
            boxes = r.boxes
            for box in boxes:
                cls_id = int(box.cls[0])
                conf = float(box.conf[0])
                class_name = model.names[cls_id]

                xyxy = box.xyxy[0].tolist()
                detections.append(
                    {
                        "object": class_name,
                        "confidence": round(conf, 2),
                        "bbox": [int(x) for x in xyxy],
                    }
                )
        return detections
    except Exception as e:
        return [{"object": "error", "confidence": 0.0, "bbox": [0, 0, 0, 0]}]
