from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import cloudinary
import cloudinary.uploader
import cloudinary.api
import os
from dotenv import load_dotenv
import shutil

load_dotenv()

app = FastAPI()

# Cloudinary Configuration
cloudinary.config(
    cloud_name=os.getenv("YOUR_CLOUD_NAME"),
    api_key=os.getenv("YOUR_API_KEY"),
    api_secret=os.getenv("YOUR_API_SECRET")
)

# Ensure static directory exists
os.makedirs("static", exist_ok=True)
os.makedirs("temp", exist_ok=True)

@app.post("/upload")
async def upload_media(file: UploadFile = File(...)):
    temp_path = f"temp/{file.filename}"
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Determine resource type
    ext = file.filename.split(".")[-1].lower()
    image_ext = ["jpg", "jpeg", "png", "gif", "webp"]
    video_ext = ["mp4", "mov", "avi", "mkv"]
    audio_ext = ["mp3", "wav", "aac", "flac", "m4a"]

    if ext in image_ext:
        resource_type = "image"
    elif ext in video_ext:
        resource_type = "video"
    elif ext in audio_ext:
        resource_type = "video"  # Cloudinary treats audio as video
    else:
        resource_type = "raw"  # Everything else is 'raw'

    try:
        response = cloudinary.uploader.upload(
            temp_path,
            resource_type=resource_type
        )
        os.remove(temp_path)
        return response
    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/media")
async def get_media():
    try:
        all_media = []
        # Fetch from all three major resource types in Cloudinary
        for rtype in ["image", "video", "raw"]:
            response = cloudinary.api.resources(resource_type=rtype, max_results=50)
            items = response.get("resources", [])
            for res in items:
                actual_type = res.get("resource_type")
                
                # Refine type for display
                if actual_type == "video":
                    if res.get("format") in ["mp3", "wav", "aac", "flac", "m4a"]:
                        display_type = "audio"
                    else:
                        display_type = "video"
                else:
                    display_type = actual_type

                all_media.append({
                    "url": res.get("secure_url"),
                    "type": display_type,
                    "public_id": res.get("public_id"),
                    "format": res.get("format"),
                    "created_at": res.get("created_at")
                })
        
        # Sort by creation date (newest first)
        all_media.sort(key=lambda x: x.get("created_at", ""), reverse=True)
            
        return all_media
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/", response_class=HTMLResponse)
async def read_index():
    with open("static/index.html", "r", encoding="utf-8") as f:
        return f.read()

app.mount("/static", StaticFiles(directory="static"), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
