import google.generativeai as genai
from app.core.config import get_settings
import json

settings = get_settings()
genai.configure(api_key=settings.GEMINI_API_KEY)

vision_model = genai.GenerativeModel("models/gemini-2.0-flash")

async def analyze_image(base64_img: str, prompt: str) -> str:
    """Analyzes a base64 encoded image using Gemini."""
    # Gemini Python SDK supports dict dict for image: {'mime_type': 'image/png', 'data': ...}
    image_part = {"mime_type": "image/png", "data": base64_img}
    
    response = await vision_model.generate_content_async([prompt, image_part])
    return response.text

async def verify_action_success(before_img: str, after_img: str, action_description: str) -> dict:
    """Compares before and after images to verify if the action succeeded."""
    
    prompt = f"""
    You are a QA automation expert.
    I performed this action: "{action_description}".
    
    Image 1 is BEFORE the action.
    Image 2 is AFTER the action.
    
    Did the action have the expected visual effect? (e.g. did the page navigate, did a modal open, did the form fill?)
    
    Return a JSON object with:
    - "success": boolean
    - "explanation": string
    - "suggestion": string (if failed, what should I try next?)
    """
    
    img1 = {"mime_type": "image/png", "data": before_img}
    img2 = {"mime_type": "image/png", "data": after_img}
    
    try:
        response = await vision_model.generate_content_async([prompt, img1, img2])
        content = response.text.strip()
        
        if content.startswith("```json"):
            content = content.replace("```json", "").replace("```", "")
        elif content.startswith("```"):
            content = content.replace("```", "")
            
        return json.loads(content)
    except Exception as e:
        return {"success": False, "explanation": f"Vision analysis failed: {str(e)}", "suggestion": "Retry"}
