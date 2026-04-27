# Step 5 — Білінг: Stripe + Plan Management

## Роль
Ти — Senior Backend Engineer з досвідом Stripe інтеграцій.
Реалізуєш freemium → paid upgrade для "AI Resume Optimizer".

## Передумова
- Step 1–4 виконані
- `User.plan` поле існує (Enum: FREE/PAID)
- `Subscription` модель існує (Step 2)

---

## Завдання цього кроку

1. Stripe Checkout для upgrade FREE → PAID ($19/міс)
2. Webhook handler для синхронізації статусу підписки
3. API endpoints для білінгу
4. Middleware перевірки плану

---

## Структура

```
backend/app/billing_module/
├── __init__.py
├── plans.py      # константи планів
├── stripe.py     # Stripe API клієнт + Checkout
├── webhook.py    # Stripe webhook handler
└── usage.py      # rate limit перевірки (вже є в Step 3, уточнення тут)
```

---

## `billing_module/plans.py`

```python
from enum import Enum

class Plan(str, Enum):
    FREE = "FREE"
    PAID = "PAID"

PLAN_CONFIG = {
    Plan.FREE: {
        "name": "Free",
        "price": 0,
        "daily_requests": 3,
        "features": ["parse_resume", "extract_skills", "analyze_job"],
    },
    Plan.PAID: {
        "name": "Pro",
        "price": 19,  # USD/міс
        "daily_requests": None,  # безліміт
        "features": "__all__",
    }
}

STRIPE_PRICE_ID = "price_..."  # з Stripe Dashboard (env var: STRIPE_PRICE_ID)
```

---

## `billing_module/stripe.py`

```python
import stripe
from app.core.config import settings

stripe.api_key = settings.STRIPE_SECRET_KEY

async def create_checkout_session(
    user: User,
    success_url: str,
    cancel_url: str,
) -> str:
    """Повертає Stripe Checkout URL"""

    # Знайти або створити Stripe Customer
    if not user.subscription or not user.subscription.stripe_customer_id:
        customer = stripe.Customer.create(
            email=user.email,
            name=user.name,
            metadata={"user_id": str(user.id)}
        )
        customer_id = customer.id
    else:
        customer_id = user.subscription.stripe_customer_id

    session = stripe.checkout.Session.create(
        customer=customer_id,
        payment_method_types=["card"],
        line_items=[{
            "price": settings.STRIPE_PRICE_ID,
            "quantity": 1,
        }],
        mode="subscription",
        success_url=success_url + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=cancel_url,
        metadata={"user_id": str(user.id)}
    )

    return session.url

async def create_billing_portal_session(
    customer_id: str,
    return_url: str,
) -> str:
    """Stripe Customer Portal для управління підпискою (cancel, update card)"""
    portal = stripe.billing_portal.Session.create(
        customer=customer_id,
        return_url=return_url,
    )
    return portal.url
```

---

## `billing_module/webhook.py`

```python
import stripe
from fastapi import Request, HTTPException

async def handle_stripe_webhook(request: Request, db: AsyncSession):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except stripe.error.SignatureVerificationError:
        raise HTTPException(400, "Invalid webhook signature")

    handlers = {
        "checkout.session.completed":       _on_checkout_completed,
        "customer.subscription.updated":    _on_subscription_updated,
        "customer.subscription.deleted":    _on_subscription_canceled,
        "invoice.payment_failed":           _on_payment_failed,
    }

    handler = handlers.get(event.type)
    if handler:
        await handler(event.data.object, db)

    return {"status": "ok"}


async def _on_checkout_completed(session, db: AsyncSession):
    user_id = session.metadata.get("user_id")
    customer_id = session.customer
    subscription_id = session.subscription

    stripe_sub = stripe.Subscription.retrieve(subscription_id)

    # Upsert Subscription
    await subscription_repo.upsert(user_id, {
        "stripe_customer_id": customer_id,
        "stripe_subscription_id": subscription_id,
        "status": "active",
        "current_period_end": datetime.fromtimestamp(stripe_sub.current_period_end),
    })

    # Оновити User.plan → PAID
    await user_repo.update(user_id, {"plan": "PAID"})


async def _on_subscription_updated(subscription, db: AsyncSession):
    # Оновити статус і current_period_end
    ...

async def _on_subscription_canceled(subscription, db: AsyncSession):
    # User.plan → FREE, Subscription.status → canceled
    ...

async def _on_payment_failed(invoice, db: AsyncSession):
    # Subscription.status → past_due
    # (опційно: надіслати email через зовнішній сервіс)
    ...
```

---

## API Endpoints — `api/v1/billing.py`

```python
# POST /billing/checkout
#   auth: get_current_user
#   body: { success_url: str, cancel_url: str }
#   → create_checkout_session → повернути { checkout_url }

# POST /billing/portal
#   auth: get_current_user
#   перевірити: user має subscription зі stripe_customer_id
#   → create_billing_portal_session → повернути { portal_url }

# GET /billing/status
#   auth: get_current_user
#   повернути:
#   {
#     "plan": "FREE" | "PAID",
#     "daily_requests_used": int,
#     "daily_requests_limit": 3 | null,
#     "subscription": {
#       "status": "active" | "canceled" | ...,
#       "current_period_end": datetime | null
#     } | null
#   }

# POST /billing/webhook
#   НЕ auth (Stripe підписує запит)
#   → handle_stripe_webhook
```

---

## Dependency: `require_paid_plan`

```python
async def require_paid_plan(
    current_user: User = Depends(get_current_user)
) -> User:
    """Використовувати як Depends на платних endpoints"""
    if current_user.plan != Plan.PAID:
        raise HTTPException(
            status_code=402,
            detail={"upgrade_required": True, "feature": "paid_plan"}
        )
    return current_user
```

Додати `require_paid_plan` до:
- `GET /results/{id}/export`
- `GET /results/{id}` → full_content, cover_letter, interview_qa

---

## ENV змінні (додати до backend .env)

```
STRIPE_SECRET_KEY=sk_test_...
STRIPE_PUBLISHABLE_KEY=pk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_PRICE_ID=price_...
```

---

## Тестування webhook локально

```bash
# Stripe CLI для локального тестування
stripe listen --forward-to localhost:8000/api/v1/billing/webhook

# Симулювати успішну оплату
stripe trigger checkout.session.completed
```

---

## Результат кроку
- [ ] `billing_module/` з 4 файлами
- [ ] Stripe Checkout Session (redirect до Stripe)
- [ ] Customer Portal (cancel/manage підписка)
- [ ] Webhook handler (4 події)
- [ ] `GET /billing/status` endpoint
- [ ] `require_paid_plan` dependency
- [ ] User.plan автоматично оновлюється через webhook

---

## Що НЕ реалізовувати на цьому кроці
- Frontend сторінки — Steps 6–7
- Email нотифікації — Roadmap
