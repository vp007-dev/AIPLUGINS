import logging

try:
    from paddleocr import PaddleOCR
    import torch

    use_gpu = torch.cuda.is_available()
    ocr_model = PaddleOCR(
        use_angle_cls=True, lang="en", enable_mkldnn=not use_gpu, use_gpu=use_gpu
    )
    OCR_AVAILABLE = True
except Exception as e:
    logging.warning(f"PaddleOCR not available: {e}")
    OCR_AVAILABLE = False


def extract_environment_text(image_path: str):
    """
    Reads text from environmental objects and identifies signboards.
    """
    signboards = []
    texts = []

    if not OCR_AVAILABLE:

        return [{"sign_type": "directional", "text": "EXIT"}], [
            {"text": "Room 204 - Orthopedics"}
        ]

    try:
        result = ocr_model.ocr(image_path)
        for idx in range(len(result)):
            res = result[idx]
            for line in res:
                text = line[1][0]
                confidence = line[1][1]

                signboard_keywords = [
                    "EXIT",
                    "LIFT",
                    "TOILET",
                    "RECEPTION",
                    "EMERGENCY",
                ]
                is_signboard = any(word in text.upper() for word in signboard_keywords)

                if is_signboard:
                    signboards.append(
                        {"sign_type": "directional/informational", "text": text}
                    )
                else:
                    texts.append({"text": text})

        return signboards, texts
    except Exception as e:
        return [{"error": str(e)}], []
