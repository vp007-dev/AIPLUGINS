from huggingface_hub import InferenceClient
from dotenv import load_dotenv
import os
import json

load_dotenv()

client = InferenceClient(
    api_key=os.getenv("HF_TOKEN")
)

def extract_workflow(image_url):

    prompt = """
Analyze this workflow, flowchart, process diagram, or decision tree.

Extract:

1. All nodes
2. All connections between nodes
3. Starting node
4. Ending node

Return ONLY valid JSON.

Schema:

{
    "document_type":"workflow",
    "start_node":"",
    "end_node":"",
    "nodes":[],
    "edges":[]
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