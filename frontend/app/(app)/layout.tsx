import type { Metadata } from "next";
import { getServerSession } from "next-auth";
import { redirect } from "next/navigation";
import { authOptions } from "@/lib/auth";
import type { Session } from "next-auth";
import { Sidebar } from "@/components/layout/Sidebar";

export const metadata: Metadata = {
  title: "Dashboard — ResumeAI",
  description: "Manage your resume analyses",
};

export default async function AppLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const session = (await getServerSession(authOptions)) as Session | null;

  if (!session?.accessToken) {
    redirect("/login");
  }

  return (
    <div className="flex h-screen bg-bg">
      <Sidebar />
      <main className="flex-1 overflow-auto p-6 pb-20 animate-fade-in md:pb-6">
        {children}
      </main>
    </div>
  );
}
