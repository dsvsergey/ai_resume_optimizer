"""AI test-case generation from OpenAPI schema."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.ai_module.test_generator import TestSuite, generate_test_cases
from app.core.security import get_current_user

router = APIRouter(prefix="/generate-tests", tags=["tools"])


class GenerateTestsRequest(BaseModel):
    openapi_schema: dict


@router.post("", response_model=TestSuite)
async def generate_tests(
    body: GenerateTestsRequest,
    current_user=Depends(get_current_user),
):
    """Generate test cases for a given OpenAPI schema."""
    return await generate_test_cases(body.openapi_schema)
