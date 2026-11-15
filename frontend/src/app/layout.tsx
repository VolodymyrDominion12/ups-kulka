import type { Metadata, Viewport } from "next";
import { Comfortaa, Cormorant_Garamond, Manrope } from "next/font/google";
import type { ReactNode } from "react";

import { SHOP } from "@/shared/config/shop";

import "./globals.css";

const comfortaa = Comfortaa({
  subsets: ["cyrillic", "latin"],
  variable: "--font-comfortaa",
  weight: ["600", "700"],
});

// Italic accent for highlighted words in the home slider (specs/018-home-slider).
const cormorant = Cormorant_Garamond({
  subsets: ["cyrillic", "latin"],
  variable: "--font-cormorant",
  weight: ["500", "600"],
  style: ["italic"],
});

const manrope = Manrope({
  subsets: ["cyrillic", "latin"],
  variable: "--font-manrope",
  weight: ["400", "500", "600", "700", "800"],
});

export const metadata: Metadata = {
  metadataBase: new URL(SHOP.siteUrl),
  title: {
    default: "УПС! Кулька — повітряні кульки в Києві",
    template: "%s | УПС! Кулька",
  },
  description:
    "Композиції, фонтани й фотозони з гелієвих кульок у Києві. Самовивіз або доставка таксі.",
  openGraph: { siteName: SHOP.name, locale: "uk_UA", type: "website" },
};

// No maximumScale here: customers must be able to zoom (accessibility).
export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#ffffff",
};

const localBusinessJsonLd = {
  "@context": "https://schema.org",
  "@type": "LocalBusiness",
  name: SHOP.name,
  description:
    "Композиції, фонтани й фотозони з гелієвих кульок у Києві. Самовивіз або доставка таксі.",
  url: SHOP.siteUrl,
  telephone: SHOP.phone,
  sameAs: [SHOP.instagramUrl],
  address: {
    "@type": "PostalAddress",
    addressLocality: SHOP.city,
    addressCountry: "UA",
  },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="uk" className={`${comfortaa.variable} ${manrope.variable} ${cormorant.variable}`}>
      <body className="min-h-screen bg-surface text-ink antialiased">
        {children}
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(localBusinessJsonLd) }}
        />
      </body>
    </html>
  );
}
