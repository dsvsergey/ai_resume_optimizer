"""UpgradePlanUseCase — initiates Stripe Checkout / Customer Portal flow.

Billing module (Step 5) will provide the concrete Stripe implementation.
The use case only knows about ports.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class UpgradePlanInput:
    user_id: str
    email: str
    return_url: str


@dataclass
class UpgradePlanOutput:
    checkout_url: str


class UpgradePlanUseCase:
    """
    Creates a Stripe Checkout session and returns the redirect URL.
    stripe_client is injected — the use case stays decoupled from Stripe SDK.
    """

    def __init__(self, stripe_client=None):
        self.stripe_client = stripe_client

    async def execute(self, input: UpgradePlanInput) -> UpgradePlanOutput:
        if self.stripe_client is None:
            raise NotImplementedError("Billing module not yet configured (Step 5)")

        checkout_url = await self.stripe_client.create_checkout_session(
            user_id=input.user_id,
            email=input.email,
            return_url=input.return_url,
        )
        return UpgradePlanOutput(checkout_url=checkout_url)
