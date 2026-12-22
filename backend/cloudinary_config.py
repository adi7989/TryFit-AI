import cloudinary
import cloudinary.uploader
import os
import uuid
from dotenv import load_dotenv

load_dotenv()

CLOUDINARY_CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME")
CLOUDINARY_API_KEY = os.getenv("CLOUDINARY_API_KEY")
CLOUDINARY_API_SECRET = os.getenv("CLOUDINARY_API_SECRET")

is_cloudinary_configured = bool(CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET)

if is_cloudinary_configured:
    cloudinary.config(
        cloud_name=CLOUDINARY_CLOUD_NAME,
        api_key=CLOUDINARY_API_KEY,
        api_secret=CLOUDINARY_API_SECRET,
        secure=True
    )

# Local fallback directory (mounted as static files under /uploads)
LOCAL_UPLOADS_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(LOCAL_UPLOADS_DIR, exist_ok=True)

_original_upload = cloudinary.uploader.upload

def fallback_upload(file, **kwargs):
    """Upload to Cloudinary if configured; otherwise save to local static storage."""
    if is_cloudinary_configured:
        try:
            return _original_upload(file, **kwargs)
        except Exception as e:
            print(f"Cloudinary upload failed ({e}), using local storage fallback.")
    
    # Save locally
    ext = ".jpg"
    public_id = kwargs.get("public_id")
    if public_id:
        clean_name = "".join(c for c in str(public_id) if c.isalnum() or c in ("-", "_")).rstrip()
        filename = f"{clean_name}_{uuid.uuid4().hex[:6]}{ext}"
    else:
        filename = f"upload_{uuid.uuid4().hex}{ext}"
    
    dest_path = os.path.join(LOCAL_UPLOADS_DIR, filename)
    
    if isinstance(file, (bytes, bytearray)):
        with open(dest_path, "wb") as f:
            f.write(file)
    elif hasattr(file, "read"):
        content = file.read()
        if isinstance(content, str):
            content = content.encode("utf-8")
        with open(dest_path, "wb") as f:
            f.write(content)
    elif isinstance(file, str):
        if os.path.exists(file):
            import shutil
            shutil.copyfile(file, dest_path)
        else:
            with open(dest_path, "w", encoding="utf-8") as f:
                f.write(file)
    
    local_url = f"http://localhost:8000/uploads/{filename}"
    return {
        "secure_url": local_url,
        "url": local_url,
        "public_id": filename
    }

# Patch upload function to guarantee image storage works seamlessly
cloudinary.uploader.upload = fallback_upload

# Folder structure for Cloudinary
CLOUDINARY_BASE_FOLDER = "virtual_wardrobe"
WARDROBE_ITEM_FOLDER = f"{CLOUDINARY_BASE_FOLDER}/wardrobe_item_images"
TRYON_IMAGE_FOLDER = f"{CLOUDINARY_BASE_FOLDER}/tryon_images"

def get_wardrobe_item_folder():
    """Get the folder path for wardrobe item images"""
    return WARDROBE_ITEM_FOLDER

def get_tryon_image_folder():
    """Get the folder path for try-on images"""
    return TRYON_IMAGE_FOLDER
