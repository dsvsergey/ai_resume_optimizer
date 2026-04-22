"""Stripe API client — Checkout Sessions and Customer Portal.

Named stripe_client.py (not stripe.py) to avoid shadowing the stripe package.
"""

from __future__ import annotations

import asyncio
import functools

import stripe
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.subscription import SubscriptionStatus
from app.models.user import User
from app.repositories.subscription_repo import SubscriptionRepository


def _configure() -> None:
    """Ensure stripe.api_key is set before any API call."""
    stripe.api_key = settings.STRIPE_SECRET_KEY


async def _run_sync(fn, *args, **kwargs):
    """Run a blocking Stripe SDK call in a thread-pool executor."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, functools.partial(fn, *args, **kwargs))


async def create_checkout_session(
    user: User,
    success_url: str,
    cancel_url: str,
    db: AsyncSession,
) -> str:
    """
    Create a Stripe Checkout Session for FREE→PAID upgrade.
    Finds or creates a Stripe Customer, then returns the hosted checkout URL.
    """
    _configure()

    sub_repo = SubscriptionRepository(db)
    subscription = await sub_repo.get_by_user(str(user.id))

    if subscription and subscription.stripe_customer_id:
        customer_id = subscription.stripe_customer_id
    else:
        customer = await _run_sync(
            stripe.Customer.create,
            email=user.email,
            name=user.name,
            metadata={"user_id": str(user.id)},
        )
        customer_id = customer.id

        # Persist customer_id immediately so parallel requests don't create duplicates
        await sub_repo.upsert(
            str(user.id),
            {"stripe_customer_id": customer_id, "status": SubscriptionStatus.PENDING},
        )

    session = await _run_sync(
        stripe.checkout.Session.create,
        customer=customer_id,
        payment_method_types=["card"],
        line_items=[{"price": settings.STRIPE_PRICE_ID, "quantity": 1}],
        mode="subscription",
        success_url=success_url + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=cancel_url,
        metadata={"user_id": str(user.id)},
    )

    return session.url


async def create_billing_portal_session(
    customer_id: str,
    return_url: str,
) -> str:
    """
    Create a Stripe Customer Portal session for subscription management
    (cancel, update payment method, view invoices).
    """
    _configure()

    portal = await _run_sync(
        stripe.billing_portal.Session.create,
        customer=customer_id,
        return_url=return_url,
    )
    return portal.url
