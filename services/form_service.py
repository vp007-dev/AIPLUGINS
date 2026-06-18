from huggingface_hub import InferenceClient
from dotenv import load_dotenv
import os
import json

load_dotenv()

client = InferenceClient(
    api_key=os.getenv("HF_TOKEN")
)

def extract_form(image_url):

    prompt = """
Analyze this form.

Extract ALL form fields.

Rules:
1. Detect labels and values.
2. Return key-value pairs.
3. Preserve original field names.
4. Return ONLY valid JSON.

Example:

{
    "Name":"John Doe",
    "DOB":"01-01-2000",
    "Phone":"9876543210"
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
        return {"raw_response": result}