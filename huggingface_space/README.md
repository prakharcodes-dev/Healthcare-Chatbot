---
title: MedGemma Demo API
sdk: gradio
sdk_version: 5.38.2
app_file: app.py
---

# MedGemma demo

This Space is a limited-quota demo. Select **ZeroGPU** in Space settings. Free hosting requires an eligible Hugging Face account. GPU requests use the caller's quota and may queue or fail.

Request access to [Google's MedGemma 4B model](https://huggingface.co/google/medgemma-4b-it) and accept its terms. In the Space's **Settings → Secrets**, set `HF_TOKEN` to a read token with model access and `MEDGEMMA_API_KEY` to the same private key used by Render. Never commit tokens or keys.

Upload the files in this directory to the Space. Keep the model access token in Secrets. The Space API is `/predict` and takes a message and the shared API key. Use only non-identifiable demonstration prompts until privacy and clinical safeguards have been reviewed.

In Render set `MEDGEMMA_PROVIDER=hf_zerogpu`, `HF_MEDGEMMA_SPACE=owner/space-name`, `HF_TOKEN` to a token that can access the Space, and keep `MEDGEMMA_API_KEY` identical to the Space secret. Restart Render. Set `MEDGEMMA_PROVIDER=fastapi` to return to the existing provider.
