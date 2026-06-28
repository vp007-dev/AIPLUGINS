import base64
import os
import mimetypes

def get_inference_image_url(image_path: str) -> str:
    """
    Checks if the image_path is a local file path. If it exists,
    reads it and converts it into a base64 data URI suitable for Hugging Face InferenceClient.
    Otherwise, returns the image_path unchanged.
    """
    if not image_path:
        return image_path
        
    # If it is already a web URL or data URI, return as-is
    if image_path.startswith("http://") or image_path.startswith("https://") or image_path.startswith("data:"):
        return image_path
        
    # If it exists on the local filesystem, convert to base64 data URI
    if os.path.exists(image_path):
        mime_type, _ = mimetypes.guess_type(image_path)
        if not mime_type:
            mime_type = "image/jpeg"
        try:
            with open(image_path, "rb") as f:
                data = f.read()
                base64_str = base64.b64encode(data).decode("utf-8")
                return f"data:{mime_type};base64,{base64_str}"
        except Exception as e:
            print(f"Error encoding local file to base64: {e}")
            
    return image_path
