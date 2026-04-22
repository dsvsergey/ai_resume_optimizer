"""AI-powered test case generation from OpenAPI schema."""

from pydantic import BaseModel

from app.ai_module.client import call_llm_structured


class TestCase(BaseModel):
    endpoint: str
    method: str
    description: str
    input: dict
    expected_status: int
    expected_response_contains: list[str]


class TestSuite(BaseModel):
    test_cases: list[TestCase]


TEST_GEN_PROMPT = """\
Generate comprehensive test cases for these API endpoints.
Cover: happy path, validation errors, auth errors, and edge cases.
Return ONLY valid JSON:
{{
  "test_cases": [
    {{
      "endpoint": "/api/v1/...",
      "method": "POST",
      "description": "...",
      "input": {{}},
      "expected_status": 200,
      "expected_response_contains": ["field_name"]
    }}
  ]
}}

OpenAPI schema:
{schema}
"""


async def generate_test_cases(openapi_schema: dict) -> TestSuite:
    """Generate a test suite from an OpenAPI schema dict."""
    prompt = TEST_GEN_PROMPT.format(schema=str(openapi_schema)[:4000])
    return await call_llm_structured(
        model="openai/gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        schema=TestSuite,
        max_tokens=2000,
    )
