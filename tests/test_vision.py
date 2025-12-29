import pytest
import os
from app.agent.vision import analyze_image, verify_action_success

# Basic Base64 roughly representing a white 1x1 pixel
TINY_IMG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAAAAAA6fptVAAAACklEQVR4nGNiAAAABgADNjd8qAAAAABJRU5ErkJggg=="

@pytest.mark.asyncio
async def test_vision_llm_connectivity():
    if not os.getenv("OPENAI_API_KEY"):
        pytest.skip("OPENAI_API_KEY not set")
    
    response = await analyze_image(TINY_IMG, "What color is this image?")
    assert response is not None
    print(f"Vision Response: {response}")

@pytest.mark.asyncio
async def test_verify_action_success_mock():
    # Emulates a call to the verifier
    if not os.getenv("OPENAI_API_KEY"):
        pytest.skip("OPENAI_API_KEY not set")

    result = await verify_action_success(TINY_IMG, TINY_IMG, "Clicked button")
    assert "success" in result
    print(f"Verification Result: {result}")
