import os
from google import genai
from google.genai import types
from google.cloud import modelarmor_v1

PROJECT_ID = os.getenv("PROJECT_ID")
REGION = os.getenv("REGION", "us-central1")
MODEL_ARMOR_TEMPLATE = os.getenv("MODEL_ARMOR_TEMPLATE", "")

client = genai.Client(vertexai=True, project=PROJECT_ID, location=REGION)


def sanitize_prompt_with_model_armor(prompt: str) -> tuple[bool, str]:
    if not MODEL_ARMOR_TEMPLATE:
        return True, prompt

    armor_client = modelarmor_v1.ModelArmorClient(
        client_options={"api_endpoint": f"modelarmor.{REGION}.rep.googleapis.com"}
    )
    request = modelarmor_v1.SanitizeUserPromptRequest(
        name=MODEL_ARMOR_TEMPLATE,
        user_prompt_data=modelarmor_v1.DataItem(text=prompt),
    )
    response = armor_client.sanitize_user_prompt(request=request)
    if response.sanitization_result.filter_match_state == modelarmor_v1.FilterMatchState.MATCH_FOUND:
        return False, "Blocked by Model Armor security policy."
    return True, prompt


def generate_reasoning(system_instruction: str, user_content: str, model: str = "gemini-2.5-flash") -> str:
    response = client.models.generate_content(
        model=model,
        contents=user_content,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=0.2,
            max_output_tokens=2048,
        ),
    )
    return response.text or "No analysis generated."
