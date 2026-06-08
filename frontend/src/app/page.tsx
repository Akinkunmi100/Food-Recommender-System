"use client";

import { useState, useEffect } from "react";
import { getTrendingDishes, getDishes, type Dish } from "@/lib/api";
import Navbar from "@/components/Navbar";
import HeroSection from "@/components/HeroSection";
import TrendingSection from "@/components/TrendingSection";
import DishGrid from "@/components/DishGrid";
import Footer from "@/components/Footer";

export default function HomePage() {
  const [trending, setTrending] = useState<Dish[]>([]);
  const [dishes, setDishes] = useState<Dish[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeRegion, setActiveRegion] = useState<string | null>(null);

  useEffect(() => {
    async function loadData() {
      try {
        const [trendingData, allDishes] = await Promise.all([
          getTrendingDishes(6).catch(() => []),
          getDishes({ limit: "12" }).catch(() => []),
        ]);
        setTrending(trendingData);
        setDishes(allDishes);
      } catch {
        // Fail silently — UI shows empty state
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  const filterByRegion = async (region: string | null) => {
    setActiveRegion(region);
    setLoading(true);
    try {
      const filtered = await getDishes(
        region ? { region, limit: "12" } : { limit: "12" }
      );
      setDishes(filtered);
    } catch {
      setDishes([]);
    }
    setLoading(false);
  };

  return (
    <>
      <Navbar />
      <main>
        <HeroSection />

        <TrendingSection dishes={trending} loading={loading} />

        <section className="section" id="explore">
          <div className="container">
            <div style={{ marginBottom: 32 }}>
              <h2 style={{ fontSize: 28, fontWeight: 700, marginBottom: 8 }}>
                Explore Nigerian Cuisine
              </h2>
              <p style={{ color: "var(--text-secondary)" }}>
                Browse dishes across 6 culinary regions
              </p>
            </div>

            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 32 }}>
              {[
                { key: null, label: "All Regions" },
                { key: "yoruba", label: "🟡 Yoruba" },
                { key: "igbo", label: "🟢 Igbo" },
                { key: "hausa_fulani", label: "🔴 Hausa-Fulani" },
                { key: "efik_delta", label: "🔵 Efik/Delta" },
                { key: "middle_belt", label: "🟤 Middle Belt" },
                { key: "diaspora_adapted", label: "🌍 Diaspora" },
              ].map(({ key, label }) => (
                <button
                  key={label}
                  className={`tag ${activeRegion === key ? "tag-active" : ""}`}
                  onClick={() => filterByRegion(key)}
                >
                  {label}
                </button>
              ))}
            </div>

            <DishGrid dishes={dishes} loading={loading} />
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
