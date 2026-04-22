"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useSession } from "next-auth/react";
import {
  LayoutDashboard,
  FileText,
  Briefcase,
  BarChart2,
  CreditCard,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { BottomNav } from "./BottomNav";

const navItems = [
  { href: "/dashboard", icon: LayoutDashboard, label: "Dashboard" },
  { href: "/resume/upload", icon: FileText, label: "My Resumes" },
  { href: "/job", icon: Briefcase, label: "Jobs" },
  { href: "/results", icon: BarChart2, label: "Results" },
];

export function Sidebar() {
  const pathname = usePathname();
  const { data: session } = useSession();

  const userName = session?.user?.name ?? "User";
  const userEmail = session?.user?.email ?? "";
  const userPlan = (session?.user?.plan ?? "FREE").toUpperCase();
  const avatarLetter = userName.charAt(0).toUpperCase();

  return (
    <>
      {/* Desktop sidebar — visible on xl (≥1280px) */}
      <aside className="hidden xl:flex xl:w-60 xl:flex-col xl:border-r xl:border-bg-border xl:bg-bg-surface">
        {/* Logo */}
        <div className="flex h-16 items-center border-b border-bg-border px-6">
          <span className="text-lg font-bold text-text-primary">
            Resume<span className="text-accent">AI</span>
          </span>
        </div>

        {/* Nav items */}
        <nav className="flex-1 space-y-1 px-3 py-4">
          {navItems.map((item) => {
            const isActive =
              pathname === item.href || pathname.startsWith(item.href + "/");
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all duration-150",
                  isActive
                    ? "border-l-2 border-accent bg-accent/10 text-accent"
                    : "text-text-secondary hover:bg-bg-hover hover:text-text-primary",
                )}
              >
                <item.icon className="h-5 w-5 shrink-0" />
                {item.label}
              </Link>
            );
          })}

          {/* Divider */}
          <div className="my-4 border-t border-bg-border" />

          {/* Billing */}
          <Link
            href="/billing"
            className={cn(
              "flex items-center justify-between rounded-xl px-3 py-2.5 text-sm font-medium transition-all duration-150",
              pathname === "/billing" || pathname.startsWith("/billing/")
                ? "border-l-2 border-accent bg-accent/10 text-accent"
                : "text-text-secondary hover:bg-bg-hover hover:text-text-primary",
            )}
          >
            <div className="flex items-center gap-3">
              <CreditCard className="h-5 w-5 shrink-0" />
              Billing
            </div>
            <span
              className={cn(
                "rounded-full px-2 py-0.5 text-xs font-medium",
                userPlan === "PAID"
                  ? "border border-accent/30 bg-accent/10 text-accent"
                  : "bg-bg-border text-text-secondary",
              )}
            >
              {userPlan === "PAID" ? "PRO" : "FREE"}
            </span>
          </Link>
        </nav>

        {/* User info */}
        <div className="border-t border-bg-border p-4">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent/20 text-sm font-semibold text-accent">
              {avatarLetter}
            </div>
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-text-primary">
                {userName}
              </p>
              <p className="truncate text-xs text-text-secondary">{userEmail}</p>
            </div>
          </div>
        </div>
      </aside>

      {/* Tablet sidebar — icon-only on lg (768–1279px) */}
      <aside className="hidden lg:flex xl:hidden w-16 flex-col items-center border-r border-bg-border bg-bg-surface py-4">
        {/* Logo mark */}
        <div className="mb-6 flex h-8 w-8 items-center justify-center rounded-lg bg-accent/20">
          <span className="text-sm font-bold text-accent">R</span>
        </div>

        {/* Icon-only nav */}
        <nav className="flex-1 space-y-2">
          {navItems.map((item) => {
            const isActive =
              pathname === item.href || pathname.startsWith(item.href + "/");
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex h-10 w-10 items-center justify-center rounded-xl transition-all duration-150",
                  isActive
                    ? "bg-accent/10 text-accent"
                    : "text-text-secondary hover:bg-bg-hover hover:text-text-primary",
                )}
                title={item.label}
              >
                <item.icon className="h-5 w-5" />
              </Link>
            );
          })}

          <div className="my-2 w-8 border-t border-bg-border" />

          <Link
            href="/billing"
            className={cn(
              "flex h-10 w-10 items-center justify-center rounded-xl transition-all duration-150",
              pathname.startsWith("/billing")
                ? "bg-accent/10 text-accent"
                : "text-text-secondary hover:bg-bg-hover hover:text-text-primary",
            )}
            title="Billing"
          >
            <CreditCard className="h-5 w-5" />
          </Link>
        </nav>

        {/* Avatar */}
        <div className="mt-auto flex h-8 w-8 items-center justify-center rounded-full bg-accent/20 text-sm font-semibold text-accent">
          {avatarLetter}
        </div>
      </aside>

      {/* Mobile: BottomNav */}
      <BottomNav />
    </>
  );
}
