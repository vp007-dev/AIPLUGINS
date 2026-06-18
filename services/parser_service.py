from huggingface_hub import InferenceClient
from dotenv import load_dotenv
import os
import json

load_dotenv()

client = InferenceClient(
    api_key=os.getenv("HF_TOKEN")
)


def parse_document(ocr_text):

    prompt = f"""
You are an intelligent document parser.

Analyze the OCR text and return a structured JSON object.

Rules:
1. Detect document_type automatically.
2. Extract key information if present.
3. Preserve the full content.
4. Return ONLY valid JSON.
5. Do not use markdown.
6. Do not wrap output in ```.

OCR TEXT:

{ocr_text}
"""

    response = client.chat.completions.create(
        model="Qwen/Qwen3-VL-8B-Instruct:novita",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        max_tokens=2048
    )

    result = response.choices[0].message.content

    try:
        return json.loads(result)
    except:
        return {
            "raw_response": result
        }