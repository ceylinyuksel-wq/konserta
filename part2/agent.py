"""AI agent: natural language -> SQL.   Owner: Artun (Member 1)

The agent has ONE job: translate a question into ONE read-only SELECT query.
It never runs the query; the user does that with the Run button.

OpenRouter is used through the `openai` library, as in guide.ipynb
(sections 2, 8 and 9). The instructions are in prompts/system_prompt.txt.

main.py calls:
    generate_sql(question, schema, api_key, model)
and gets one of:
    {"type": "sql",     "text": "SELECT ..."}
    {"type": "message", "text": "I can only read data."}
or an AgentError with a short message for the user.
"""
import os
import re

import openai
from openai import OpenAI

PROMPT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "prompts", "system_prompt.txt")
TIMEOUT_SECONDS = 60
REFUSAL_PREFIX = "NO_QUERY"


class AgentError(Exception):
    """API or model problem, with a message that can be shown to the user."""


def load_system_prompt():
    """Read the agent's instructions from prompts/system_prompt.txt."""
    try:
        with open(PROMPT_FILE, encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise AgentError("The prompt file prompts/system_prompt.txt is missing.") from e


def ask_ai(api_key, model, system_prompt, user_prompt):
    """Send the instructions and the input to OpenRouter (guide.ipynb, section 8)."""
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
        timeout=TIMEOUT_SECONDS,
        max_retries=0,
    )
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
    except openai.AuthenticationError as e:
        raise AgentError("The OpenRouter API key is wrong. Check it in main.py.") from e
    except openai.NotFoundError as e:
        raise AgentError(f"The model '{model}' was not found on OpenRouter. "
                         "Check the model name in main.py.") from e
    except openai.RateLimitError as e:
        raise AgentError("The model is busy or the free limit was reached "
                         "(error 429). Please wait a little and try again.") from e
    except openai.APITimeoutError as e:
        raise AgentError(f"The model did not answer within {TIMEOUT_SECONDS} seconds. "
                         "Please try again.") from e
    except openai.APIConnectionError as e:
        raise AgentError("Could not reach OpenRouter. Check your internet connection.") from e
    except openai.APIError as e:
        raise AgentError(f"The AI model could not answer: {e}") from e

    if not response.choices or not response.choices[0].message.content:
        raise AgentError("The model returned an empty answer. Please try again.")
    return response.choices[0].message.content


def clean_reply(reply):
    """Remove Markdown code blocks (```sql ... ```) and extra spaces."""
    text = reply.strip()
    text = re.sub(r"^```[a-zA-Z]*\s*", "", text)   # opening ``` or ```sql
    text = re.sub(r"\s*```$", "", text)             # closing ```
    return text.strip()


def generate_sql(question, schema, api_key, model):
    """Translate one question into one SELECT query. Does not execute it."""
    user_prompt = f"Database schema:\n{schema}\n\nQuestion:\n{question}"
    text = clean_reply(ask_ai(api_key, model, load_system_prompt(), user_prompt))

    if not text:
        raise AgentError("The model returned an empty answer. Please try again.")

    # The agent refused: a request to change data, or an unanswerable question
    if text.upper().startswith(REFUSAL_PREFIX):
        message = text.split(":", 1)[1].strip() if ":" in text else ""
        return {"type": "message",
                "text": message or "The agent could not write a query for this question."}

    # Anything that is not a query (e.g. an explanation) is shown as a message
    if not text.upper().startswith(("SELECT", "WITH")):
        return {"type": "message",
                "text": "The agent could not write a SQL query for this question. "
                        "Please rephrase it."}

    return {"type": "sql", "text": text}
