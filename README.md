# Product Parser

A production-grade Python script that extracts structured product data
from raw, unstructured text using the **OpenAI API**.

---



Given messy, unstructured text like:

```
"Nike Air Max 90 – great for running, just ₹4,500 only!"
```

It returns a clean, validated JSON object:

```json
{
  "name": "Nike Air Max 90",
  "price": 4500.0,
  "category": "Footwear"
}
```

This mirrors real-world NLP pipelines used in e-commerce scraping,
product cataloguing, and data ingestion systems.

---

## Project Structure

```
product-parser/
├── product_parser.py        # Main extraction logic
├── test_inputs.py           # 7 diverse test cases + results saver
├── requirements.txt         # Python dependencies
├── .env                     # Real key — NEVER commit this
├── sample_outputs/
│   └── results.json         # Real output saved from test runs
└── README.md                # This file
```

---

## How to Set Up

### Step 1 — Open a terminal in  project folder

```bash
cd product-parser
```

### Step 2 — Create a virtual environment

```bash
python -m venv venv
```

Activate it:

```bash

venv\Scripts\activate


```

We  will see `(venv)` appear at the start of your terminal line.

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Add  OpenAI API key

Copy the example file:

```bash
cp .env.example .env
```

Open `.env` and paste your key:

```
OPENAI_API_KEY=sk-...-real-key-here...
```

> Never commit `.env` to version control — it contains  real key.
> The `.env.example` file is safe to commit — it has no real credentials.

---

## How to Run



```bash
python product_parser.py
```

Actual output from a real run:

```
Model : gpt-5.4
Input : Nike Air Max 90  great for running, just ₹4,500 only!
Output: {
  "name": "Nike Air Max 90",
  "price": 4500.0,
  "category": "Footwear"
}
```

###  Full test suite (all 7 inputs, both approaches)

```bash
python test_inputs.py
```

This runs all 7 test cases through both `function_calling` and
`json_mode` approaches. Results are printed to the console and
saved automatically to `sample_outputs/results.json`.

Actual console output from a real run:

```
===========================================================================
#    APPROACH               NAME                         PRICE      CATEGORY
===========================================================================
1    function_calling       Nike Air Max 90              4500.00    Footwear
1    json_mode              Nike Air Max 90              4500.00    Running Shoes
2    function_calling       Sony WH-1000XM5              349.99     Electronics
2    json_mode              Sony WH-1000XM5              349.99     Electronics
3    function_calling       Handmade brown leather wall  850.00     Accessories
3    json_mode              Handmade brown leather wall  850.00     accessories
4    function_calling       Organic green tea powder     null       Health & Wellness
4    json_mode              Organic green tea powder     null       health & wellness
5    function_calling       ASUS ROG Strix laptop        120000.00  Gaming
5    json_mode              ASUS ROG Strix laptop        120000.00  gaming laptop
6    function_calling       Adidas Ultraboost 22         179.95     Footwear
6    json_mode              Adidas Ultraboost 22 runnin  179.95     sportswear
7    function_calling       BlueAir 411 air purifier     99.00      Home Appliances
7    json_mode              BlueAir 411 air purifier     99.00      Air Purifier
===========================================================================
```

### Use it in the  code

```python
from product_parser import parse_product

# Approach 1 — Function Calling 
result = parse_product("Sony WH-1000XM5 | Electronics | $349.99")

# Approach 2 — JSON Mode 
result = parse_product(
    "Organic green tea, no price listed",
    approach="json_mode"
)

print(result)

```

---

## Output Schema

Every successful call returns a validated dictionary:

| Field      | Type              | Notes                                   |
|------------|-------------------|-----------------------------------------|
| `name`     | `str`             | Non-empty product name                  |
| `price`    | `float` or `None` | Positive number, or `None` if not found |
| `category` | `str`             | Non-empty category label in Title Case  |

---

## Test Cases

7 diverse inputs were chosen to cover real-world edge cases:

| #  | Input Text                                 | Challenge Tested                      |
|----|--------------------------------------------|---------------------------------------|
| 1  | Nike Air Max 90, ₹4,500                    | Indian rupee symbol, casual phrasing  |
| 2  | Sony WH-1000XM5, $349.99                   | Pipe-delimited format, USD price      |
| 3  | Leather wallet, approx 850 rupees          | Approximate price, vague category     |
| 4  | Green tea powder, no price listed          | Missing price must return `null`      |
| 5  | ASUS ROG laptop, 1,20,000 INR              | Indian lakh number format             |
| 6  | Adidas Ultraboost, EUR 179.95              | Euro currency symbol                  |
| 7  | BlueAir 411 air purifier, $99              | Minimal input, inferred category      |

---

## Bonus: Approach Comparison

### Approach 1 — Function Calling (Primary, Recommended)

OpenAI's function calling feature forces the model to always invoke
the `extract_product` function with a declared JSON schema. The model
cannot return free text — it must fill in the schema fields.

```python
client.chat.completions.create(
    functions=FUNCTIONS,
    function_call={"name": "extract_product"},
    messages=[...]
)
```

The response comes back as a Python dict directly — no text parsing
needed. Field types are enforced at the schema level.

### Approach 2 — JSON Mode (Bonus)

Uses `response_format={"type": "json_object"}` to guarantee the
model always returns a JSON string. However, field names and types
are only enforced through the system prompt — not a strict schema.

```python
client.chat.completions.create(
    response_format={"type": "json_object"},
    messages=[...]
)
```

The response is a raw string that must be parsed with `json.loads()`.

---

## Bonus: Which Approach is More Reliable?

### Side-by-side results from actual test runs

The table below is taken directly from terminal output — no edits.

| Test | Function Calling output  | JSON Mode output          | Difference                          |
|------|--------------------------|---------------------------|-------------------------------------|
| 1    | `Footwear`               | `Running Shoes`           | FC: broad label / JM: too specific  |
| 2    | `Electronics`            | `Electronics`             | Both correct                        |
| 3    | `Accessories`            | `accessories`             | FC: Title Case / JM: lowercase      |
| 4    | `Health & Wellness`      | `health & wellness`       | FC: Title Case / JM: lowercase      |
| 5    | `Gaming`                 | `gaming laptop`           | FC: clean label / JM: over-verbose  |
| 6    | `Footwear`               | `sportswear`              | FC: normalised / JM: inconsistent   |
| 7    | `Home Appliances`        | `Air Purifier`            | FC: category / JM: product type     |

### Feature comparison

| Criterion                  | Function Calling           | JSON Mode                   |
|----------------------------|----------------------------|-----------------------------|
| Output always structured   | Schema-enforced            | Prompt-enforced only        |
| Field type safety          | Declared in schema         | Model decides               |
| Needs text parsing         | No — dict returned direct  | Yes — json.loads() required |
| Category casing            | Consistent Title Case      | Inconsistent across runs    |
| Best for production        | Yes                        | For quick prototypes only   |

### Conclusion

Function Calling is the correct choice for a production pipeline.
The schema forces the model to return `category` in Title Case every
time — tests 3, 4, 5, and 6 showed JSON Mode returning lowercase or
over-specific values (`accessories`, `gaming laptop`, `sportswear`)
that would cause inconsistencies in a real database or catalogue.

The clearest proof is test 7: Function Calling returned `Home Appliances`
(a reusable, normalised category label) while JSON Mode returned
`Air Purifier` (a product type, not a category at all). Over thousands
of products, JSON Mode inconsistency would silently corrupt a catalogue.

JSON Mode is acceptable for one-off scripts or prototyping where
category normalisation does not matter. For any system where downstream
code or queries depend on consistent field values, Function Calling is
the only reliable choice.

---

## Bonus: Retry with Exponential Backoff

All API calls are wrapped in `with_exponential_backoff()`, which
retries up to 3 times on transient failures:

```
Attempt 1 fails  ->  wait 1 second   ->  retry
Attempt 2 fails  ->  wait 2 seconds  ->  retry
Attempt 3 fails  ->  wait 4 seconds  ->  retry
All failed       ->  raise RuntimeError
```

Error types that trigger a retry:

- `RateLimitError`        — API quota temporarily exceeded
- `APIConnectionError`    — network issue
- `APIStatusError (5xx)`  — server-side error

Error types that do NOT retry (raised immediately):

- `APIStatusError (4xx)`  — bad request, wrong key, invalid model name

---

## Design Decisions


Function Calling forces the model to return a schema-compliant response
every time. This eliminates free-text parsing and guarantees field
types — critical for a production pipeline where malformed output
could silently break downstream systems. The real test results above
confirm this: every Function Calling category came back in clean
Title Case; JSON Mode did not.

###   python-dotenv for the API key

API keys must never be hardcoded in source code. Loading from a `.env`
file at runtime keeps secrets completely out of the codebase. The
`.env.example` file shows teammates what is needed without exposing
real credentials.



###  temperature=0

For data extraction, creativity is unwanted. Setting `temperature=0`
makes the model deterministic — the same input always produces the
same output. This also makes debugging and testing easier and more
predictable.

###  exponential backoff instead of a fixed retry delay

A fixed delay (e.g. always wait 2 seconds) can cause thundering-herd
problems when many clients retry at the same time. Exponential backoff
spreads out retries, giving the API time to recover. The doubling
pattern (1s -> 2s -> 4s) is the industry standard for this reason.

---

## Dependencies

```
openai>=1.30.0        # OpenAI Python SDK (v1 API)
python-dotenv>=1.0.0  # Loads API key from .env file
```

Install with:

```bash
pip install -r requirements.txt
```