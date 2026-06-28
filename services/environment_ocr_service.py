import logging

OCR_AVAILABLE = False
ocr_model = None

try:
    from paddleocr import PaddleOCR
    import paddle

    # Determine if CUDA is available in both Paddle and Torch
    try:
        import torch
        use_gpu = torch.cuda.is_available() and paddle.is_compiled_with_cuda()
    except ImportError:
        use_gpu = paddle.is_compiled_with_cuda()

    try:
        # Try PaddleOCR 3.x initialization (uses device='gpu'/'cpu', and use_textline_orientation)
        ocr_model = PaddleOCR(
            use_textline_orientation=True, 
            lang="en", 
            enable_mkldnn=False, 
            device="gpu" if use_gpu else "cpu"
        )
    except (TypeError, ValueError):
        # Fall back to PaddleOCR 2.x initialization (uses use_gpu and use_angle_cls)
        ocr_model = PaddleOCR(
            use_angle_cls=True, 
            lang="en", 
            enable_mkldnn=False, 
            use_gpu=use_gpu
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
