from langchain_google_genai import ChatGoogleGenerativeAI
import os
from dotenv import load_dotenv

load_dotenv()

candidates = [
    "models/gemini-1.5-flash",
    "gemini-1.5-flash-001",
    "gemini-1.5-flash-latest",
    "gemini-pro"
]

for model in candidates:
    print(f"Testing {model}...")
    try:
        llm = ChatGoogleGenerativeAI(
            model=model,
            google_api_key=os.getenv("GEMINI_API_KEY"),
            temperature=0
        )
        response = llm.invoke("Hi")
        print(f"SUCCESS with {model}: {response.content}")
        break
    except Exception as e:
        print(f"FAILED {model}: {e}")
