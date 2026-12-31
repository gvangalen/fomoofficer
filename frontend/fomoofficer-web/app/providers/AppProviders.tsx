"use client";

import { usePathname } from "next/navigation";
import AuthGuard from "@/components/auth/AuthGuard";
import InstallPWA from "@/components/ui/InstallPWA";
import { isAdminPath } from "@/lib/adminRoutes.mjs";
import { AuthProvider } from "@/components/auth/AuthProvider";
import { ModalProvider } from "@/components/modal/ModalProvider";
import { SetupProvider } from "@/app/providers/SetupProvider";
import { ActiveBotProvider } from "@/app/providers/ActiveBotProvider";
import { Toaster } from "react-hot-toast";

import { I18nProvider } from "./I18nProvider";

import { AssetProvider } from "./AssetProvider";

export default function AppProviders({ children }) {
  const path = usePathname();
  const admin = isAdminPath(path);
  return (
    <AuthProvider key={admin ? path : "app"}>
      <I18nProvider syncPreferences={!admin}>
        <ModalProvider>
          <Toaster
            position="bottom-center"
            toastOptions={{
              duration: 3000,
              style: {
                background: '#0f172a', // Deep Slate
                color: '#f8fafc',
                borderRadius: '16px',
                padding: '12px 24px',
                fontSize: '13px',
                fontWeight: '900',
                textTransform: 'uppercase',
                letterSpacing: '0.1em',
                border: '1px solid rgba(255,255,255,0.1)',
                boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.2), 0 8px 10px -6px rgba(0, 0, 0, 0.2)',
              },
              success: {
                iconTheme: {
                  primary: '#10b981', // Emerald
                  secondary: '#fff',
                },
              },
              error: {
                iconTheme: {
                  primary: '#f43f5e', // Rose
                  secondary: '#fff',
                },
              },
            }}
          />
          {admin ? children : (
            <AssetProvider>
              <ActiveBotProvider>
                <SetupProvider>
                  <AuthGuard>{children}</AuthGuard>
                  <InstallPWA />
                </SetupProvider>
              </ActiveBotProvider>
            </AssetProvider>
          )}
        </ModalProvider>
      </I18nProvider>
    </AuthProvider>
  );
}
