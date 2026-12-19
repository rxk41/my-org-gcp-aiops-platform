
import os
import logging
from typing import Tuple

from google.cloud import modelarmor_v1
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate


# ============================================================
# 1. CONFIGURATION
# ============================================================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

PROJECT_ID = os.getenv("PROJECT_ID")

# Infrastructure and Model Armor region
REGION = os.getenv("REGION", "us-central1")

# Gemini model and endpoint are configured independently
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
GEMINI_LOCATION = os.getenv("GEMINI_LOCATION", "global")

# Full Model Armor template resource name
MODEL_ARMOR_TEMPLATE = os.getenv("MODEL_ARMOR_TEMPLATE", "")


if not PROJECT_ID:
    raise RuntimeError("PROJECT_ID environment variable is required")


logger.info("Initializing AIOps LLM")
logger.info("Project: %s", PROJECT_ID)
logger.info("Gemini model: %s", GEMINI_MODEL)
logger.info("Gemini location: %s", GEMINI_LOCATION)
logger.info("Infrastructure region: %s", REGION)


# ============================================================
# 2. INITIALIZE GEMINI ON VERTEX AI
# ============================================================

llm = ChatGoogleGenerativeAI(
    model=GEMINI_MODEL,
    project=PROJECT_ID,
    location=GEMINI_LOCATION,
    vertexai=True,
    temperature=0.2,
    max_output_tokens=2048,
    max_retries=2,
)

logger.info("Gemini client initialized")


# ============================================================
# 3. INITIALIZE MODEL ARMOR
# ============================================================

armor_client = None

if MODEL_ARMOR_TEMPLATE:
    armor_client = modelarmor_v1.ModelArmorClient(
        client_options={
            "api_endpoint": f"modelarmor.{REGION}.rep.googleapis.com"
        }
    )
    logger.info("Model Armor enabled")
else:
    logger.warning(
        "MODEL_ARMOR_TEMPLATE is not configured. "
        "Prompt sanitization is currently bypassed."
    )


# ============================================================
# 4. MODEL ARMOR PROMPT SANITIZATION
# ============================================================

def sanitize_prompt(prompt: str) -> Tuple[bool, str]:

    if not armor_client or not MODEL_ARMOR_TEMPLATE:
        return True, prompt

    try:
        request = modelarmor_v1.SanitizeUserPromptRequest(
            name=MODEL_ARMOR_TEMPLATE,
            user_prompt_data=modelarmor_v1.DataItem(
                text=prompt
            ),
        )

        response = armor_client.sanitize_user_prompt(
            request=request
        )

        filter_state = (
            response.sanitization_result.filter_match_state
        )

        if filter_state == modelarmor_v1.FilterMatchState.MATCH_FOUND:
            logger.warning("Prompt blocked by Model Armor")
            return False, "Blocked by Model Armor security policy."

        return True, prompt

    except Exception:
        logger.exception("Model Armor sanitization failed")

        # Fail closed: do not send an uninspected prompt to Gemini.
        raise


# ============================================================
# 5. PROMPT TEMPLATE
# ============================================================

prompt_template = ChatPromptTemplate.from_messages([
    (
        "system",
        "{system_instruction}"
    ),
    (
        "human",
        "{user_content}"
    )
])


# ============================================================
# 6. LANGCHAIN EXECUTION CHAIN
# ============================================================

chain = prompt_template | llm


# ============================================================
# 7. GENERATE AI REASONING
# ============================================================

def generate_reasoning(
    system_instruction: str,
    user_content: str
) -> str:

    logger.info("Starting AI reasoning")

    # Sanitize user-provided content before sending to Gemini
    allowed, safe_content = sanitize_prompt(user_content)

    if not allowed:
        return safe_content

    try:
        response = chain.invoke({
            "system_instruction": system_instruction,
            "user_content": safe_content,
        })

        result = response.content

        if isinstance(result, str):
            return result

        return str(result)

    except Exception:
        logger.exception("Gemini reasoning failed")
        raise
