import type { Metadata } from "next";
import "./globals.css";
import "maplibre-gl/dist/maplibre-gl.css";
import Header from "../components/Header";
export const metadata: Metadata = { title: "PoshanAI | Nutrition Intelligence", description: "Explore nutrition patterns through a geographic intelligence workspace." };
export default function Layout({children}: Readonly<{children: React.ReactNode}>) {
 return <html lang="en"><body><Header />{children}<footer className="footer"><span>PoshanAI · Nutrition Intelligence</span><span>Understand Nutrition. Discover Patterns. Improve Communities.</span></footer></body></html>;
}

