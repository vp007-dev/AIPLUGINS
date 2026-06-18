from huggingface_hub import InferenceClient
from dotenv import load_dotenv
import os
import json

load_dotenv()

client = InferenceClient(
    api_key=os.getenv("HF_TOKEN")
)

def describe_scene(image_path):
    prompt = """
Analyze this image and provide a highly detailed, structured description of the scene.
Include information about:
- The main subjects or objects
- The background and environment
- Lighting, colors, and atmosphere
- Any text or signage visible
- Relationships between objects/people
- Emotional or thematic elements
Return the result strictly as a valid JSON object with the keys:
"main_subjects", "environment", "lighting_and_atmosphere", "text_visible", "relationships", "overall_summary"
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

    content = result.choices[0].message.content
    try:
        
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        
        return json.loads(content)
    except Exception as e:
        
        return {"raw_description": content}
