
import os
import httpx


AI_SERVICE_URL = os.getenv(
    "AI_SERVICE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


def get_ai_response(message):
    if not isinstance(message, str) or not message.strip():
        return {
            "success": False,
            "error": "Message cannot be empty."
        }

    try:
        response = httpx.post(
            f"{AI_SERVICE_URL}/chat",
            json={"message": message.strip()},
            timeout=190.0
        )

        response.raise_for_status()

        return {
            "success": True,
            "data": response.json()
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

    except httpx.RequestError:
        return {
            "success": False,
            "error": "AI service is currently unavailable."
        }
