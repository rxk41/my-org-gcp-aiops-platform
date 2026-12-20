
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

REGION = os.getenv("REGION", "us-central1")

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
GEMINI_LOCATION = os.getenv("GEMINI_LOCATION", "global")

# This environment variable can contain either:
#   aiops-security-template
# OR a complete resource name.
MODEL_ARMOR_TEMPLATE = os.getenv("MODEL_ARMOR_TEMPLATE", "").strip()

# Model Armor template location
MODEL_ARMOR_LOCATION = os.getenv("MODEL_ARMOR_LOCATION", REGION)

if not PROJECT_ID:
    raise RuntimeError("PROJECT_ID environment variable is required")

logger.info("Initializing AIOps LLM")
logger.info("Project: %s", PROJECT_ID)
logger.info("Gemini model: %s", GEMINI_MODEL)
logger.info("Gemini location: %s", GEMINI_LOCATION)
logger.info("Infrastructure region: %s", REGION)
logger.info("Model Armor location: %s", MODEL_ARMOR_LOCATION)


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
# 3. BUILD MODEL ARMOR RESOURCE NAME
# ============================================================

armor_client = None
MODEL_ARMOR_TEMPLATE_NAME = ""

if MODEL_ARMOR_TEMPLATE:

    if MODEL_ARMOR_TEMPLATE.startswith("projects/"):
        # Accept a complete resource name if supplied.
        MODEL_ARMOR_TEMPLATE_NAME = MODEL_ARMOR_TEMPLATE
    else:
        # Convert the template ID into its full resource name.
        MODEL_ARMOR_TEMPLATE_NAME = (
            f"projects/{PROJECT_ID}/"
            f"locations/{MODEL_ARMOR_LOCATION}/"
            f"templates/{MODEL_ARMOR_TEMPLATE}"
        )

    expected_prefix = (
        f"projects/{PROJECT_ID}/"
        f"locations/{MODEL_ARMOR_LOCATION}/templates/"
    )

    if not MODEL_ARMOR_TEMPLATE_NAME.startswith(expected_prefix):
        raise RuntimeError(
            "MODEL_ARMOR_TEMPLATE resource name does not match "
            "the configured project and location."
        )

    armor_client = modelarmor_v1.ModelArmorClient(
        client_options={
            "api_endpoint": (
                f"modelarmor.{MODEL_ARMOR_LOCATION}.rep.googleapis.com"
            )
        }
    )

    logger.info("Model Armor enabled")
    logger.info(
        "Model Armor template resource: %s",
        MODEL_ARMOR_TEMPLATE_NAME
    )

else:
    logger.warning(
        "MODEL_ARMOR_TEMPLATE is not configured. "
        "Prompt sanitization is disabled."
    )


# ============================================================
# 4. MODEL ARMOR PROMPT SANITIZATION
# ============================================================

def sanitize_prompt(prompt: str) -> Tuple[bool, str]:

    if not armor_client or not MODEL_ARMOR_TEMPLATE_NAME:
        return True, prompt

    if not prompt or not prompt.strip():
        return False, "Empty prompts are not allowed."

    try:
        request = modelarmor_v1.SanitizeUserPromptRequest(
            name=MODEL_ARMOR_TEMPLATE_NAME,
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

        logger.info("Model Armor prompt inspection completed")

        return True, prompt

    except Exception:
        logger.exception("Model Armor sanitization failed")

        # Fail closed: never send an uninspected prompt to Gemini.
        raise


# ============================================================
# 5. PROMPT TEMPLATE
# ============================================================

prompt_template = ChatPromptTemplate.from_messages([
    ("system", "{system_instruction}"),
    ("human", "{user_content}")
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

    # Sanitize untrusted user and agent content before Gemini.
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
