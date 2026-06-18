from huggingface_hub import InferenceClient
from dotenv import load_dotenv
import os
import json

load_dotenv()

client = InferenceClient(
    api_key=os.getenv("HF_TOKEN")
)

def classify_document(image_url):

    prompt = """
Analyze this document.

First classify it into ONE of these categories:

- application_form
- medical_record
- invoice
- letter
- certificate
- government_document
- table_document
- math_document
- workflow
- other

Then extract all text.

Return ONLY JSON in this format:

{
  "document_type": "",
  "language": "",
  "summary": "",
  "content": ""
}
"""

    response = client.chat.completions.create(
        model="Qwen/Qwen3-VL-8B-Instruct:novita",
        messages=[
            {
                "role":"user",
                "content":[
                    {
                        "type":"text",
                        "text":prompt
                    },
                    {
                        "type":"image_url",
                        "image_url":{
                            "url":image_url
                        }
                    }
                ]
            }
        ],
        max_tokens=4096
    )

    result = response.choices[0].message.content

    try:
        return json.loads(result)
    except:
        return {
            "raw_response": result
        }