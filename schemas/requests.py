from pydantic import BaseModel


class DocumentRequest(BaseModel):
    image_url: str
