
import os

import httpx
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from .safety.triage import check_emergency
from .ml.predict import predict_message


OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "medgemma:4b")
AI_SERVICE_API_KEY = os.getenv("MEDGEMMA_API_KEY", os.getenv("AI_SERVICE_API_KEY", ""))


app = FastAPI(
    title="Healthcare AI Service",
    description="Healthcare AI service powered by MedGemma, Ollama and Machine Learning",
    version="1.1.0"
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    model: str
    predicted_category: str
    response: str
    disclaimer: str


@app.get("/")
async def home():
    return {
        "service": "Healthcare AI Service",
        "status": "running"
    }


@app.get("/health")
async def health():
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            result = await client.get(
                f"{OLLAMA_BASE_URL}/api/tags"
            )
            result.raise_for_status()

        models = result.json().get("models", [])

        model_available = any(model.get("name") == OLLAMA_MODEL for model in models)

        return {
            "service": "running",
            "ollama_connected": True,
            "model": OLLAMA_MODEL,
            "model_available": model_available
        }

    except httpx.HTTPStatusError as error:
        return {"service": "running", "ollama_connected": True, "model": OLLAMA_MODEL,
                "model_available": False, "ollama_error": f"Ollama returned HTTP {error.response.status_code}"}
    except (httpx.RequestError, ValueError) as error:
        return {"service": "running", "ollama_connected": False, "model": OLLAMA_MODEL,
                "model_available": False, "ollama_error": str(error)}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, x_api_key: str | None = Header(default=None)):
    if not AI_SERVICE_API_KEY:
        raise HTTPException(status_code=503, detail="AI service authentication is not configured")
    if x_api_key != AI_SERVICE_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")

    safety_result = check_emergency(request.message)

    if safety_result["is_emergency"]:
        return ChatResponse(
            model=OLLAMA_MODEL,
            predicted_category="emergency",
            response=(
                "Your message mentions a potentially serious symptom. "
                "Please seek emergency medical assistance immediately. "
                "In India, call 112 or go to the nearest emergency department. "
                "Do not delay urgent care while using this chatbot."
            ),
            disclaimer=(
                "This is an automated safety alert, not a medical diagnosis."
            )
        )

    try:
        ml_result = predict_message(request.message)
        predicted_category = ml_result["predicted_category"]

    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="ML model not found. Run train.py first."
        )

    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a medical information assistant. "
                    "Explain health information clearly and cautiously. "
                    "Do not claim to diagnose diseases or prescribe treatment. "
                    "Do not present uncertain information as fact. "
                    "For potentially serious or emergency symptoms, "
                    "recommend prompt professional medical attention."
                )
            },
            {
                "role": "user",
                "content": request.message
            }
        ],
        "stream": False,
        "options": {
            "temperature": 0.2
        }
    }

    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            result = await client.post(
                f"{OLLAMA_BASE_URL}/api/chat",
                json=payload
            )

            result.raise_for_status()
            data = result.json()

        answer = data.get("message", {}).get("content", "").strip()

        if not answer:
            raise HTTPException(
                status_code=502,
                detail="The AI model returned an empty response"
            )

        return ChatResponse(
            model=OLLAMA_MODEL,
            predicted_category=predicted_category,
            response=answer,
            disclaimer=(
                "This response is for general health information. "
                "It is not a medical diagnosis or a substitute "
                "for professional medical care."
            )
        )

    except httpx.ConnectError:
        raise HTTPException(
            status_code=503,
            detail="Cannot connect to the Ollama server"
        )

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="The AI model took too long to respond"
        )

    except httpx.HTTPStatusError:
        raise HTTPException(
            status_code=502,
            detail="Ollama returned an error"
        )
    except ValueError:
        raise HTTPException(status_code=502, detail="Ollama returned an invalid response")
