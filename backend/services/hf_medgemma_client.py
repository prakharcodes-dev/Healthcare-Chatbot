"""Optional Hugging Face Space adapter. The existing FastAPI provider remains the default."""
import logging
import os
from concurrent.futures import TimeoutError

logger = logging.getLogger(__name__)


def get_hf_response(message):
    space = os.getenv("HF_MEDGEMMA_SPACE", "").strip()
    token = os.getenv("HF_TOKEN", "").strip()
    key = os.getenv("MEDGEMMA_API_KEY", "").strip()
    if not space or not token or not key:
        return {"success": False, "error": "AI service authentication is not configured."}

    try:
        from gradio_client import Client
        client = Client(space, token=token, verbose=False)
        job = client.submit(message, key, api_name="/predict")
        try:
            answer = job.result(timeout=190)
        except TimeoutError:
            job.cancel()
            return {"success": False, "error": "AI service timed out."}
        if not isinstance(answer, str) or not answer.strip():
            return {"success": False, "error": "AI service returned an invalid response."}
        return {
            "success": True,
            "data": {
                "response": answer.strip(),
                "predicted_category": None,
                "model": "MedGemma 4B",
                "disclaimer": "For general health information only. Consult a qualified healthcare professional for personal advice.",
            },
        }
    except Exception as error:
        # Exception text may contain prompts or credentials.
        logger.warning("Hugging Face MedGemma request failed (%s)", type(error).__name__)
        return {"success": False, "error": "AI service is currently unavailable."}
