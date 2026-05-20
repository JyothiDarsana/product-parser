"""
product_parser.py
=================
Production-grade script that extracts structured product data from raw,
unstructured text using the OpenAI API.

Two extraction approaches are implemented:
  1. Function Calling  — primary, most reliable (forces structured output)
  2. JSON Mode         — bonus, using response_format={"type":"json_object"}

Both return a validated dict:
    {"name": str, "price": float|None, "category": str}
"""

import json
import time
import os
import logging
from typing import Optional

import openai
from openai import OpenAI
from dotenv import load_dotenv

# Configuration


load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


MODEL = "gpt-5.4"

MAX_RETRIES = 3
INITIAL_BACKOFF = 1.0  


FUNCTIONS = [
    {
        "name": "extract_product",
        "description": (
            "Extract structured product information from unstructured text. "
            "Always call this function with whatever data you can find. "
            "If the price is not mentioned, set price to null. "
            "Infer a sensible category if none is explicitly stated."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": (
                        "The product name. Must be a non-empty string."
                    ),
                },
                "price": {
                    "type": ["number", "null"],
                    "description": (
                        "The product price as a positive float. "
                        "Return null if no price is found. Never return 0."
                    ),
                },
                "category": {
                    "type": "string",
                    "description": (
                        "The product category (e.g. Footwear, Electronics, "
                        "Accessories, Health & Wellness, Gaming)."
                    ),
                },
            },
            "required": ["name", "price", "category"],
        },
    }
]


def validate_product(data: dict) -> dict:
    """
    Validate and normalise a parsed product dictionary.

    Rules
    -----
    - name     : non-empty string
    - price    : positive float  OR  None  (never 0)
    - category : non-empty string

    Parameters
    ----------
    data : dict
        Raw parsed dict from the API response.

    Returns
    -------
    dict
        Validated product dict.

    Raises
    ------
    ValueError
        If name or category is missing/empty, or price is invalid.
    """
    name = data.get("name", "")
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"Invalid product name: {name!r}")

    price = data.get("price")
    if price is not None:
        try:
            price = float(price)
        except (TypeError, ValueError):
            raise ValueError(
                f"Price cannot be converted to float: {price!r}"
            )
        if price <= 0:
            raise ValueError(f"Price must be positive, got {price}")

    category = data.get("category", "")
    if not isinstance(category, str) or not category.strip():
        raise ValueError(f"Invalid category: {category!r}")

    return {
        "name": name.strip(),
        "price": price,
        "category": category.strip(),
    }




def with_exponential_backoff(fn, *args, **kwargs):
    """
    Call fn with args/kwargs, retrying on transient API errors.

    Waits 1s, 2s, 4s between attempts (exponential backoff).
    Client errors (4xx) are not retried — they propagate immediately.

    Parameters
    ----------
    fn : callable
        The function to call.
    *args, **kwargs
        Forwarded to fn.

    Returns
    -------
    Any
        Whatever fn returns on success.

    Raises
    ------
    RuntimeError
        If all retries are exhausted.
    """
    backoff = INITIAL_BACKOFF
    last_exc: Optional[Exception] = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return fn(*args, **kwargs)

        except openai.RateLimitError as exc:
            last_exc = exc
            logger.warning(
                "Rate limit hit (attempt %d/%d). Retrying in %.1fs ...",
                attempt, MAX_RETRIES, backoff,
            )

        except openai.APIStatusError as exc:
            if exc.status_code and exc.status_code < 500:
                raise  # client errors (4xx) — don't retry
            last_exc = exc
            logger.warning(
                "API error %s (attempt %d/%d). Retrying in %.1fs ...",
                exc.status_code, attempt, MAX_RETRIES, backoff,
            )

        except openai.APIConnectionError as exc:
            last_exc = exc
            logger.warning(
                "Connection error (attempt %d/%d). Retrying in %.1fs ...",
                attempt, MAX_RETRIES, backoff,
            )

        time.sleep(backoff)
        backoff *= 2  

    raise RuntimeError(
        f"All {MAX_RETRIES} retries failed."
    ) from last_exc




def _call_function_calling(client: OpenAI, text: str) -> dict:
    """
    Internal: call OpenAI with function_call forced, return raw dict.

    Parameters
    ----------
    client : OpenAI
        Authenticated OpenAI client instance.
    text : str
        Raw product description text.

    Returns
    -------
    dict
        Raw parsed arguments from the function call.

    Raises
    ------
    ValueError
        If the response contains no function_call or invalid JSON.
    """
    response = client.chat.completions.create(
        model=MODEL,
        temperature=0,
        functions=FUNCTIONS,
        function_call={"name": "extract_product"},  # force the call
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a product data extraction engine. "
                    "Extract product details and call the "
                    "extract_product function."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Extract product info from this text:\n\n{text}"
                ),
            },
        ],
    )

    message = response.choices[0].message

    if not message.function_call:
        raise ValueError("API response contained no function_call.")

    raw_args = message.function_call.arguments
    try:
        return json.loads(raw_args)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"function_call.arguments is not valid JSON: {raw_args!r}"
        ) from exc


def extract_with_function_calling(text: str) -> dict:
    """
    Extract product data using OpenAI function calling (primary approach).

    The model is forced to call ``extract_product``, so the response is
    always a structured JSON object — never free text.

    Parameters
    ----------
    text : str
        Raw, unstructured product description.

    Returns
    -------
    dict
        Validated product dict:
        {"name": str, "price": float|None, "category": str}
    """
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    raw = with_exponential_backoff(_call_function_calling, client, text)
    return validate_product(raw)




def _call_json_mode(client: OpenAI, text: str) -> dict:
    """
    Internal: call OpenAI with response_format=json_object, return dict.

    Parameters
    ----------
    client : OpenAI
        Authenticated OpenAI client instance.
    text : str
        Raw product description text.

    Returns
    -------
    dict
        Raw parsed dict from the model's JSON response.

    Raises
    ------
    ValueError
        If the model returns invalid JSON.
    """
    response = client.chat.completions.create(
        model=MODEL,
        temperature=0,
        response_format={"type": "json_object"},  # JSON mode
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a product data extraction engine. "
                    "Always respond with ONLY a valid JSON object "
                    "with exactly these keys:\n"
                    '  "name"     : string  (product name, never empty)\n'
                    '  "price"    : number or null  '
                    "(numeric value only, null if not found)\n"
                    '  "category" : string  (product category, never empty)\n'
                    "No extra keys. No markdown. No explanation."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Extract product info from this text:\n\n{text}"
                ),
            },
        ],
    )

    raw_text = response.choices[0].message.content.strip()
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Model returned invalid JSON: {raw_text!r}"
        ) from exc


def extract_with_json_mode(text: str) -> dict:
    """
    Extract product data using OpenAI JSON mode (bonus approach).

    Uses response_format={"type": "json_object"} to guarantee a JSON
    response, but field types and schema are enforced only via the prompt.

    Parameters
    ----------
    text : str
        Raw, unstructured product description.

    Returns
    -------
    dict
        Validated product dict:
        {"name": str, "price": float|None, "category": str}
    """
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    raw = with_exponential_backoff(_call_json_mode, client, text)
    return validate_product(raw)




def parse_product(text: str, approach: str = "function_calling") -> dict:
    """
    High-level entry point for product parsing.

    Parameters
    ----------
    text : str
        Raw product description text.
    approach : str
        "function_calling" (default) or "json_mode".

    Returns
    -------
    dict
        Validated product dict.

    Raises
    ------
    ValueError
        For unsupported approach strings or validation failures.
    """
    if approach == "function_calling":
        return extract_with_function_calling(text)
    elif approach == "json_mode":
        return extract_with_json_mode(text)
    else:
        raise ValueError(
            f"Unknown approach: {approach!r}. "
            "Choose 'function_calling' or 'json_mode'."
        )



if __name__ == "__main__":
    sample = "Nike Air Max 90  great for running, just ₹4,500 only!"
    print("Model :", MODEL)
    print("Input :", sample)
    result = parse_product(sample)
    print("Output:", json.dumps(result, indent=2))