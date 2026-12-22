import hmac
import os

os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

import gradio as gr
import spaces
import torch
from transformers import AutoProcessor, Gemma3ForConditionalGeneration

from triage import check_emergency

MODEL_ID = "google/medgemma-4b-it"
MODEL_TOKEN = os.environ.get("HF_TOKEN")
API_KEY = os.environ.get("MEDGEMMA_API_KEY")
if not MODEL_TOKEN or not API_KEY:
    raise RuntimeError("Configure HF_TOKEN and MEDGEMMA_API_KEY in Space secrets.")

processor = AutoProcessor.from_pretrained(MODEL_ID, token=MODEL_TOKEN)
model = Gemma3ForConditionalGeneration.from_pretrained(
    MODEL_ID, token=MODEL_TOKEN, torch_dtype=torch.bfloat16, device_map="cuda"
).eval()


@spaces.GPU(duration=120)
def generate(message):
    messages = [
        {"role": "system", "content": [{"type": "text", "text": (
            "Provide cautious general health information. Do not diagnose or prescribe. "
            "For urgent symptoms recommend immediate professional care."
        )}]},
        {"role": "user", "content": [{"type": "text", "text": message}]},
    ]
    inputs = processor.apply_chat_template(
        messages, add_generation_prompt=True, tokenize=True,
        return_dict=True, return_tensors="pt"
    ).to(model.device)
    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=256, do_sample=False)
    return processor.decode(output[0][inputs["input_ids"].shape[-1]:], skip_special_tokens=True).strip()


def predict(message, key):
    if not isinstance(key, str) or not hmac.compare_digest(key, API_KEY):
        raise gr.Error("Invalid API key.")
    if not isinstance(message, str) or not message.strip() or len(message) > 4000:
        raise gr.Error("Enter a message of up to 4,000 characters.")
    if check_emergency(message)["is_emergency"]:
        return "If you may be experiencing a medical emergency, seek emergency care immediately. Do not wait for the chatbot."
    return generate(message.strip())


with gr.Blocks() as demo:
    gr.Markdown("# MedGemma demo\nGeneral information only. Not a medical diagnosis.")
    message = gr.Textbox(label="Message", max_lines=8)
    key = gr.Textbox(label="API key", type="password")
    result = gr.Textbox(label="Response")
    gr.Button("Submit").click(predict, [message, key], result, api_name="predict")

demo.queue().launch()
