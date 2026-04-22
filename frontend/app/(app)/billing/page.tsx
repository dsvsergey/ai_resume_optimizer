"use client";

import { useEffect, useState } from "react";
import { useSession } from "next-auth/react";
import { useSearchParams } from "next/navigation";
import { Zap, CheckCircle, Calendar } from "lucide-react";
import { toast } from "sonner";
import { api, type BillingStatus, ApiError } from "@/lib/api";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { ProgressBar } from "@/components/ui/ProgressBar";

const FREE_FEATURES = [
  "3 analyses per day",
  "Basic keyword matching",
  "Resume parsing",
];

const PRO_FEATURES = [
  "Unlimited analyses",
  "Full AI optimization",
  "Rewritten resume",
  "Cover letter generation",
  "Interview Q&A prep",
  "PDF / DOCX export",
];

export default function BillingPage() {
  const { data: session } = useSession();
  const searchParams = useSearchParams();
  const [billing, setBilling] = useState<BillingStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [checkoutLoading, setCheckoutLoading] = useState(false);
  const [portalLoading, setPortalLoading] = useState(false);

  useEffect(() => {
    const success = searchParams.get("success");
    const canceled = searchParams.get("canceled");
    if (success) toast.success("Welcome to Pro! Your subscription is now active.");
    if (canceled) toast.info("Checkout canceled.");
  }, [searchParams]);

  useEffect(() => {
    if (!session) return;
    api
      .getBillingStatus(session)
      .then(setBilling)
      .catch(() => toast.error("Failed to load billing info"))
      .finally(() => setLoading(false));
  }, [session]);

  async function handleUpgrade() {
    if (!session) return;
    setCheckoutLoading(true);
    try {
      const origin = window.location.origin;
      const { checkout_url } = await api.createCheckout(
        {
          success_url: `${origin}/billing?success=1`,
          cancel_url: `${origin}/billing?canceled=1`,
        },
        session,
      );
      window.location.href = checkout_url;
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Failed to start checkout");
      setCheckoutLoading(false);
    }
  }

  async function handlePortal() {
    if (!session) return;
    setPortalLoading(true);
    try {
      const { portal_url } = await api.createPortal(
        `${window.location.origin}/billing`,
        session,
      );
      window.location.href = portal_url;
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Failed to open portal");
      setPortalLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-xl animate-fade-in space-y-4">
        <div className="h-8 w-48 animate-pulse rounded-xl bg-bg-surface" />
        <div className="h-64 animate-pulse rounded-2xl bg-bg-surface" />
      </div>
    );
  }

  const isPro = billing?.plan === "PAID";
  const used = billing?.daily_requests_used ?? 0;
  const limit = billing?.daily_requests_limit ?? 3;
  const usagePct = limit ? Math.min((used / limit) * 100, 100) : 0;

  const periodEnd = billing?.subscription?.current_period_end
    ? new Date(billing.subscription.current_period_end).toLocaleDateString("en-US", {
        month: "long",
        day: "numeric",
        year: "numeric",
      })
    : null;

  return (
    <div className="mx-auto max-w-xl animate-fade-in">
      <h1 className="mb-8 text-2xl font-bold text-text-primary">Billing</h1>

      {isPro ? (
        <Card padding="lg">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-lg font-semibold text-text-primary">Pro Plan</h2>
            <Badge variant="premium">PRO</Badge>
          </div>

          {periodEnd && (
            <div className="mb-4 flex items-center gap-2 text-sm text-text-secondary">
              <Calendar className="h-4 w-4" />
              Renews on {periodEnd}
            </div>
          )}

          <ul className="mb-6 space-y-2">
            {PRO_FEATURES.map((f) => (
              <li key={f} className="flex items-center gap-2 text-sm text-text-primary">
                <CheckCircle className="h-4 w-4 text-success" />
                {f}
              </li>
            ))}
          </ul>

          <Button variant="ghost" loading={portalLoading} onClick={handlePortal}>
            Manage subscription
          </Button>
        </Card>
      ) : (
        <div className="space-y-6">
          {/* Current usage */}
          <Card padding="md">
            <div className="mb-3 flex items-center justify-between">
              <p className="text-sm font-medium text-text-primary">Daily usage</p>
              <span className="text-xs text-text-secondary">
                {used} / {limit} analyses
              </span>
            </div>
            <ProgressBar value={usagePct} />
          </Card>

          {/* Upgrade card */}
          <Card padding="lg">
            <div className="mb-4 flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent/10">
                <Zap className="h-5 w-5 text-accent" />
              </div>
              <div>
                <h2 className="font-semibold text-text-primary">Free Plan</h2>
                <p className="text-xs text-text-secondary">Upgrade to unlock full optimization</p>
              </div>
            </div>

            <ul className="mb-6 space-y-2">
              {FREE_FEATURES.map((f) => (
                <li key={f} className="flex items-center gap-2 text-sm text-text-secondary">
                  <CheckCircle className="h-4 w-4 text-text-muted" />
                  {f}
                </li>
              ))}
            </ul>

            <Button
              variant="primary"
              className="w-full"
              loading={checkoutLoading}
              onClick={handleUpgrade}
            >
              Upgrade to Pro — $19/mo
            </Button>
          </Card>
        </div>
      )}
    </div>
  );
}
