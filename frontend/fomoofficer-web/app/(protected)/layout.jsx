"use client";

import { Suspense } from "react";
import { usePathname } from "next/navigation";
import { isAdminPath } from "@/lib/adminRoutes.mjs";
import AdminShell from "@/components/admin/AdminShell";
import FinnWorkspaceShell from "@/components/finn/FinnWorkspaceShell";
import AppActivityTracker from "@/components/analytics/AppActivityTracker";

export default function ProtectedLayout({ children }) {
  if (isAdminPath(usePathname())) return <Suspense fallback={null}><AdminShell>{children}</AdminShell></Suspense>;
  return <FinnWorkspaceShell><AppActivityTracker />{children}</FinnWorkspaceShell>;
}
