"""Billing endpoints.

POST /billing/checkout  — start Stripe Checkout for FREE→PAID upgrade
POST /billing/portal    — open Stripe Customer Portal (manage/cancel subscription)
GET  /billing/status    — current plan + daily usage
POST /billing/webhook   — Stripe webhook (signature-verified, no auth)
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.billing_module import stripe_client, webhook
from app.billing_module.usage import get_billing_status
from app.core.cache import get_redis
from app.core.database import get_db_session
from app.core.security import get_current_user
from app.models.user import User
from app.repositories.subscription_repo import SubscriptionRepository

router = APIRouter(prefix="/billing", tags=["billing"])


# ---------------------------------------------------------------------------
# Request/Response schemas
# ---------------------------------------------------------------------------

class CheckoutRequest(BaseModel):
    success_url: str
    cancel_url: str


class PortalRequest(BaseModel):
    return_url: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/checkout")
async def create_checkout(
    body: CheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Create a Stripe Checkout session for upgrading FREE → PAID.
    Returns { checkout_url } — redirect the user there.
    """
    try:
        url = await stripe_client.create_checkout_session(
            user=current_user,
            success_url=body.success_url,
            cancel_url=body.cancel_url,
            db=db,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Stripe error: {exc}",
        )

    return {"checkout_url": url}


@router.post("/portal")
async def create_portal(
    body: PortalRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Open Stripe Customer Portal so the user can cancel or update their card.
    Requires an existing subscription with a stripe_customer_id.
    """
    sub_repo = SubscriptionRepository(db)
    subscription = await sub_repo.get_by_user(str(current_user.id))

    if not subscription or not subscription.stripe_customer_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active subscription found. Please upgrade first.",
        )

    try:
        url = await stripe_client.create_billing_portal_session(
            customer_id=subscription.stripe_customer_id,
            return_url=body.return_url,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Stripe error: {exc}",
        )

    return {"portal_url": url}


@router.get("/status")
async def billing_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    redis: Redis = Depends(get_redis),
):
    """
    Return current plan, daily usage, and subscription details.

    Response shape:
    {
        "plan": "FREE" | "PAID",
        "daily_requests_used": int,
        "daily_requests_limit": 3 | null,
        "subscription": { "status": str, "current_period_end": datetime | null } | null
    }
    """
    usage = await get_billing_status(
        user_id=str(current_user.id),
        plan=current_user.plan.value,
        redis=redis,
    )

    sub_repo = SubscriptionRepository(db)
    subscription = await sub_repo.get_by_user(str(current_user.id))

    sub_data = None
    if subscription:
        sub_data = {
            "status": subscription.status.value if hasattr(subscription.status, "value") else subscription.status,
            "current_period_end": subscription.current_period_end,
        }

    return {**usage, "subscription": sub_data}


@router.post("/webhook", status_code=status.HTTP_200_OK)
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db_session),
):
    """
    Receive Stripe webhook events. Verified by Stripe-Signature header.
    No authentication — Stripe signs the payload.
    """
    return await webhook.handle_stripe_webhook(request, db)
