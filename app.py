from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
import os
import uvicorn
from dotenv import load_dotenv

load_dotenv()

from routers import ocr, scene, mobility

app = FastAPI(
    title="AI Document Intelligence Plugin",
    description="Advanced OCR and document understanding system",
    version="1.0.0",
)

os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.include_router(ocr.router)
app.include_router(scene.router)
app.include_router(mobility.router)


@app.get("/", tags=["Health"])
async def root():
    return {"message": "Welcome to AI Document Intelligence Plugin API"}


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
