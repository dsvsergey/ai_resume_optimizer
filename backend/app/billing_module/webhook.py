"""Stripe webhook handler.

Processes 4 events:
  checkout.session.completed       → activate subscription, set User.plan=PAID
  customer.subscription.updated    → sync period_end / status changes
  customer.subscription.deleted    → cancel subscription, set User.plan=FREE
  invoice.payment_failed           → mark subscription as past_due

Endpoint: POST /api/v1/billing/webhook  (unauthenticated — verified by Stripe signature)
"""

from __future__ import annotations

import asyncio
import functools
from datetime import datetime, timezone

import stripe
from fastapi import HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.repositories.subscription_repo import SubscriptionRepository
from app.repositories.base import BaseRepository
from app.models.user import User


async def _run_sync(fn, *args, **kwargs):
    """Run a blocking Stripe SDK call in a thread-pool executor."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, functools.partial(fn, *args, **kwargs))


async def handle_stripe_webhook(request: Request, db: AsyncSession) -> dict:
    """
    Verify the Stripe signature, dispatch to the appropriate handler,
    and return {"status": "ok"}.
    Raises HTTP 400 on invalid signature.
    """
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")

    try:
        event = await _run_sync(
            stripe.Webhook.construct_event,
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET,
        )
    except stripe.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid webhook signature")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Webhook error: {exc}")

    handlers = {
        "checkout.session.completed":    _on_checkout_completed,
        "customer.subscription.updated": _on_subscription_updated,
        "customer.subscription.deleted": _on_subscription_canceled,
        "invoice.payment_failed":        _on_payment_failed,
    }

    handler = handlers.get(event["type"])
    if handler:
        await handler(event["data"]["object"], db)

    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Event handlers
# ---------------------------------------------------------------------------

async def _on_checkout_completed(session: dict, db: AsyncSession) -> None:
    """
    Payment succeeded — activate subscription and upgrade user to PAID.
    """
    user_id: str = session.get("metadata", {}).get("user_id", "")
    customer_id: str = session.get("customer", "")
    subscription_id: str = session.get("subscription", "")

    if not user_id:
        return  # safety guard

    # Retrieve full subscription object to get period_end
    stripe_sub = await _run_sync(stripe.Subscription.retrieve, subscription_id)
    period_end = datetime.fromtimestamp(
        stripe_sub["current_period_end"], tz=timezone.utc
    )

    sub_repo = SubscriptionRepository(db)
    await sub_repo.upsert(user_id, {
        "stripe_customer_id": customer_id,
        "stripe_subscription_id": subscription_id,
        "status": "active",
        "current_period_end": period_end,
    })

    user_repo = BaseRepository(User, db)
    await user_repo.update(user_id, {"plan": "PAID"})


async def _on_subscription_updated(subscription: dict, db: AsyncSession) -> None:
    """
    Subscription changed (e.g. renewal, plan change, trial ended).
    Sync current_period_end and status.
    """
    subscription_id: str = subscription.get("id", "")
    status: str = subscription.get("status", "")
    period_end_ts = subscription.get("current_period_end")

    sub_repo = SubscriptionRepository(db)
    existing = await sub_repo.get_by("stripe_subscription_id", subscription_id)
    if existing is None:
        return

    update: dict = {"status": status}
    if period_end_ts:
        update["current_period_end"] = datetime.fromtimestamp(
            period_end_ts, tz=timezone.utc
        )

    await sub_repo.upsert(str(existing.user_id), update)

    # If subscription is active/trialing keep PAID; otherwise demote
    if status in ("active", "trialing"):
        user_repo = BaseRepository(User, db)
        await user_repo.update(str(existing.user_id), {"plan": "PAID"})


async def _on_subscription_canceled(subscription: dict, db: AsyncSession) -> None:
    """
    Subscription deleted/canceled — downgrade user to FREE.
    """
    subscription_id: str = subscription.get("id", "")

    sub_repo = SubscriptionRepository(db)
    existing = await sub_repo.get_by("stripe_subscription_id", subscription_id)
    if existing is None:
        return

    await sub_repo.upsert(str(existing.user_id), {"status": "canceled"})

    user_repo = BaseRepository(User, db)
    await user_repo.update(str(existing.user_id), {"plan": "FREE"})


async def _on_payment_failed(invoice: dict, db: AsyncSession) -> None:
    """
    Payment failed — mark subscription as past_due.
    User retains access until Stripe's dunning period ends (subscription.deleted fires).
    """
    subscription_id: str = invoice.get("subscription", "")
    if not subscription_id:
        return

    sub_repo = SubscriptionRepository(db)
    existing = await sub_repo.get_by("stripe_subscription_id", subscription_id)
    if existing is None:
        return

    await sub_repo.upsert(str(existing.user_id), {"status": "past_due"})
