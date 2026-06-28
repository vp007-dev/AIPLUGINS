import sys
import json
import time
from paddleocr import PaddleOCR

try:
    print("Initializing PaddleOCR 2.9.1 on CPU...", flush=True)
    start_init = time.time()
    ocr_model = PaddleOCR(use_angle_cls=True, lang="en", use_gpu=False)
    print(f"Model initialized in {time.time() - start_init:.2f} seconds.", flush=True)
    
    print("Running inference on CPU...", flush=True)
    start_inf = time.time()
    result = ocr_model.ocr("street-in-financial-district-of-chicago.jpg")
    print(f"Inference completed in {time.time() - start_inf:.2f} seconds.", flush=True)
    print("SUCCESS!", flush=True)
    print("RESULT:", json.dumps(result))
except Exception as e:
    import traceback
    print("FAILED:", str(e), flush=True)
    traceback.print_exc()
