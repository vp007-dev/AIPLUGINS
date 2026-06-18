from huggingface_hub import InferenceClient
from dotenv import load_dotenv
import os
import json

load_dotenv()

client = InferenceClient(
    api_key=os.getenv("HF_TOKEN")
)

def extract_formula(image_url):

    prompt = """
Analyze this image.

Extract all mathematical equations.

For each equation return:

- equation_text
- latex

Return ONLY JSON.

Schema:

{
    "document_type":"math_document",
    "equations":[]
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