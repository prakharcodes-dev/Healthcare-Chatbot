
import os
import httpx


AI_SERVICE_URL = os.getenv(
    "MEDGEMMA_API_URL",
    os.getenv("AI_SERVICE_URL", "http://127.0.0.1:8000")
).rstrip("/")

AI_SERVICE_API_KEY = os.getenv(
    "MEDGEMMA_API_KEY",
    os.getenv("AI_SERVICE_API_KEY", "")
)


def get_ai_response(message):
    if not isinstance(message, str) or not message.strip():
        return {
            "success": False,
            "error": "Message cannot be empty."
        }

    if not AI_SERVICE_API_KEY:
        return {
            "success": False,
            "error": "AI service authentication is not configured."
        }

    try:
        response = httpx.post(
            f"{AI_SERVICE_URL}/chat",
            json={"message": message.strip()},
            headers={
                "x-api-key": AI_SERVICE_API_KEY
            },
            timeout=190.0
        )

        response.raise_for_status()
        result = response.json()

        if not isinstance(result, dict):
            return {
                "success": False,
                "error": "Invalid response from AI service."
            }

        ai_text = (
            result.get("response")
            or result.get("answer")
            or result.get("reply")
            or result.get("message")
        )

        if not isinstance(ai_text, str) or not ai_text.strip():
            return {
                "success": False,
                "error": "AI service returned an empty response."
            }

        return {
            "success": True,
            "data": {
                "response": ai_text.strip(),
                "predicted_category": result.get("predicted_category"),
                "model": result.get("model", "MedGemma 4B"),
                "disclaimer": result.get(
                    "disclaimer",
                    "This information is for educational purposes only and is not a substitute for professional medical advice."
                )
            }
        }

    except httpx.TimeoutException:
        return {
            "success": False,
            "error": "AI service timed out."
        }

    except httpx.HTTPStatusError as error:
        return {
            "success": False,
            "error": f"AI service returned HTTP {error.response.status_code}."
        }

    except (httpx.RequestError, ValueError):
        return {
            "success": False,
            "error": "AI service is currently unavailable."
        }
