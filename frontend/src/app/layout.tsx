import type { Metadata } from "next";
import "./globals.css";
import ErrorBoundary from "@/components/ErrorBoundary";
import { ToastProvider } from "@/components/Toast";

export const metadata: Metadata = {
  title: "NaijaFood AI — Nigerian Food Recommender",
  description:
    "Discover culturally intelligent, medically aware, trend-conscious Nigerian food recommendations powered by AI. Explore 200+ dishes across 6 regions.",
  keywords: ["Nigerian food", "food recommender", "AI", "recipes", "Jollof Rice", "Egusi", "Nigerian cuisine"],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <ErrorBoundary>
          <ToastProvider>
            {children}
          </ToastProvider>
        </ErrorBoundary>
      </body>
    </html>
  );
}
