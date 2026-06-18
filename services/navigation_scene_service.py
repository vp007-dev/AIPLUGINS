from huggingface_hub import InferenceClient
from dotenv import load_dotenv
import os
import json

load_dotenv()

client = InferenceClient(
    api_key=os.getenv("HF_TOKEN")
)

def analyze_navigation_scene(image_path: str, risk_level: str):
    """
    Generates a complete understanding of the surrounding environment 
    and provides navigation guidance based on the image and risk level.
    """
    prompt = f"""
You are an AI Smart Mobility & Navigation Assistant for a wheelchair user or visually impaired individual.
Analyze this image and provide a scene description and navigation guidance.
The current object collision risk level is: {risk_level}.

Return the result strictly as a valid JSON object with the keys:
"scene_description" (A concise description of the environment),
"navigation_guidance" (Specific directional guidance like "Turn Left", "Stop", "Move Forward", and a reason).
"""

    try:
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
            max_tokens=1024
        )

        content = result.choices[0].message.content
        
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
            
        data = json.loads(content)
        return data.get("scene_description", ""), data.get("navigation_guidance", "")
    except Exception as e:
        
        return "An environment is visible.", {"direction": "Stop", "reason": "System processing error"}
