
import os
from google.cloud import modelarmor_v1

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate


PROJECT_ID = os.getenv("PROJECT_ID")
REGION = os.getenv("REGION", "us-central1")
MODEL_ARMOR_TEMPLATE = os.getenv("MODEL_ARMOR_TEMPLATE", "")


# 1. Connect LangChain to Gemini on Vertex AI
llm = ChatGoogleGenerativeAI(
    model="gemini-3.8-flash",
    project=PROJECT_ID,
    location=REGION,
    vertexai=True,
    temperature=0.2,
    max_output_tokens=2048,
)


# 2. Model Armor security check
def sanitize_prompt(prompt: str) -> tuple[bool, str]:

    if not MODEL_ARMOR_TEMPLATE:
        return True, prompt

    armor_client = modelarmor_v1.ModelArmorClient(
        client_options={
            "api_endpoint": f"modelarmor.{REGION}.rep.googleapis.com"
        }
    )

    request = modelarmor_v1.SanitizeUserPromptRequest(
        name=MODEL_ARMOR_TEMPLATE,
        user_prompt_data=modelarmor_v1.DataItem(text=prompt),
    )

    response = armor_client.sanitize_user_prompt(request=request)

    if response.sanitization_result.filter_match_state == (
        modelarmor_v1.FilterMatchState.MATCH_FOUND
    ):
        return False, "Blocked by Model Armor security policy."

    return True, prompt


# 3. Define LangChain prompt
prompt_template = ChatPromptTemplate.from_messages([
    ("system", "{system_instruction}"),
    ("human", "{user_content}")
])


# 4. Create LangChain chain
chain = prompt_template | llm


# 5. Generate AI reasoning
def generate_reasoning(
    system_instruction: str,
    user_content: str
) -> str:

    allowed, safe_content = sanitize_prompt(user_content)

    if not allowed:
        return safe_content

    response = chain.invoke({
        "system_instruction": system_instruction,
        "user_content": safe_content
    })

    return str(response.content)
