from huggingface_hub import InferenceClient
from dotenv import load_dotenv
import os


load_dotenv()

client = InferenceClient(
    
    api_key=os.getenv("HF_TOKEN")
)


def extract_text(image_path):
    prompt = """
Extract all text from this document.
Preserve Tables.
Return Clean Markdown.
"""

    result = client.chat.completions.create(
        model="Qwen/Qwen3-VL-8B-Instruct:novita",
         messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": image_path
                        }
                    }
                ]
            }
        ],
        max_tokens=2048
    )


    return result.choices[0].message.content

































