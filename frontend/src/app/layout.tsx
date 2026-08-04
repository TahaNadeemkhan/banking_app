import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Dummy Banking App",
  description: "Learning-focused dummy banking application"
};

export default function RootLayout({
  children
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
