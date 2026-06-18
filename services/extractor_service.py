from huggingface_hub import InferenceClient
from dotenv import load_dotenv
import os
import json

load_dotenv()

client = InferenceClient(
    api_key=os.getenv("HF_TOKEN")
)

def extract_entities(image_url):

    prompt = """
Analyze this document.

Extract:

- document_type
- names
- phone numbers
- emails
- addresses
- dates
- IDs
- organizations

Return ONLY valid JSON.

Schema:

{
  "document_type":"",
  "entities":{
      "names":[],
      "phones":[],
      "emails":[],
      "addresses":[],
      "dates":[],
      "ids":[],
      "organizations":[]
  },
  "content":""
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