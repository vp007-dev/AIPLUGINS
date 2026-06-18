from huggingface_hub import InferenceClient
from dotenv import load_dotenv
import os
import json

load_dotenv()

client = InferenceClient(
    api_key=os.getenv("HF_TOKEN")
)

def extract_table(image_url):

    prompt = """
Analyze this document.

If a table exists:

1. Extract every row.
2. Preserve column names.
3. Preserve row values.
4. Return ONLY valid JSON.

Schema:

{
    "document_type":"table_document",
    "table":[]
}

If no table exists return:

{
    "document_type":"non_table",
    "table":[]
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

    return response.choices[0].message.content