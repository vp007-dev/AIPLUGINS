from fastapi import FastAPI, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import os
import shutil
import uvicorn
from dotenv import load_dotenv

load_dotenv()


from routers import ocr, scene, mobility

app = FastAPI(
    title="AI Document Intelligence Plugin",
    description="Advanced OCR and document understanding system",
    version="1.0.0",
)

# Add CORS middleware to support WebView connections
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("uploads", exist_ok=True)
os.makedirs("static", exist_ok=True)

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(ocr.router)
app.include_router(scene.router)
app.include_router(mobility.router)


@app.post("/upload", tags=["Upload"])
async def upload_file(file: UploadFile = File(...)):
    """Uploads an image/document file and returns its local workspace path."""
    # Ensure safe filename
    filename = os.path.basename(file.filename)
    file_path = os.path.join("uploads", filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"image_url": file_path}


@app.get("/", tags=["UI"])
async def root():
    """Serves the main application frontend."""
    return FileResponse("index.html")



if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)

