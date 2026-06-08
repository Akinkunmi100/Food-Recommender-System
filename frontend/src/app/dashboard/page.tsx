"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  getProfile, getRecommendations, getVarietyScore,
  type UserProfile, type Recommendation, type VarietyScoreData
} from "@/lib/api";
import Navbar from "@/components/Navbar";
import VarietyRing from "@/components/VarietyRing";
import DishCard from "@/components/DishCard";
import styles from "./page.module.css";
import { getAuthToken } from "@/lib/auth";

export default function DashboardPage() {
  const router = useRouter();
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [varietyScore, setVarietyScore] = useState<VarietyScoreData | null>(null);
  const [activeMeal, setActiveMeal] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = getAuthToken();
    if (!token) { router.push("/login"); return; }

    async function load() {
      try {
        const [profileData, recsData, vsData] = await Promise.all([
          getProfile(token!),
          getRecommendations(token!, undefined, 6),
          getVarietyScore(token!).catch(() => null),
        ]);
        setProfile(profileData);
        setRecommendations(recsData);
        setVarietyScore(vsData);
      } catch {
        router.push("/login");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [router]);

  const filterByMeal = async (slot: string | null) => {
    setActiveMeal(slot);
    const token = getAuthToken();
    if (!token) return;
    try {
      const recs = await getRecommendations(token, slot || undefined, 6);
      setRecommendations(recs);
    } catch { /* silent */ }
  };

  if (loading) {
    return (
      <>
        <Navbar />
        <div className={styles.page}>
          <div className={styles.loadingState}>
            <div className="skeleton" style={{ width: 120, height: 120, borderRadius: "50%" }} />
            <div className="skeleton" style={{ height: 24, width: 200, marginTop: 16 }} />
          </div>
        </div>
      </>
    );
  }

  return (
    <>
      <Navbar />
      <div className={styles.page}>
        <div className="container">
          {/* Welcome + Variety Score */}
          <div className={styles.topRow}>
            <div className={styles.welcome}>
              <h1 className={styles.greeting}>
                Welcome back{profile?.full_name ? `, ${profile.full_name.split(" ")[0]}` : ""} 👋
              </h1>
              <p className={styles.tagline}>
                Here are your personalized meal recommendations
              </p>
            </div>

            <div className={styles.scoreCard}>
              <VarietyRing
                score={varietyScore?.current_score || 50}
                rank={varietyScore?.rank_label || "curious_cook"}
              />
              <div className={styles.scoreInfo}>
                <h3>Your Variety Score</h3>
                <p>
                  {varietyScore && varietyScore.current_score >= 60
                    ? "Great diversity! Keep exploring new dishes."
                    : "Try dishes from new regions to boost your score!"}
                </p>
              </div>
            </div>
          </div>

          {/* Meal Slot Filter */}
          <div className={styles.filterRow}>
            <h2 className={styles.sectionTitle}>🍽️ Today&apos;s Picks</h2>
            <div className={styles.mealFilters}>
              {[
                { key: null, label: "All", emoji: "✨" },
                { key: "breakfast", label: "Breakfast", emoji: "🌅" },
                { key: "lunch", label: "Lunch", emoji: "☀️" },
                { key: "dinner", label: "Dinner", emoji: "🌙" },
                { key: "snack", label: "Snack", emoji: "🍿" },
              ].map(({ key, label, emoji }) => (
                <button
                  key={label}
                  className={`tag ${activeMeal === key ? "tag-active" : ""}`}
                  onClick={() => filterByMeal(key)}
                >
                  {emoji} {label}
                </button>
              ))}
            </div>
          </div>

          {/* Recommendations Grid */}
          <div className={styles.recsGrid}>
            {recommendations.length > 0 ? (
              recommendations.map((rec, i) => (
                <div key={rec.dish.id} className="animate-fade-in" style={{ animationDelay: `${i * 80}ms` }}>
                  <div className={styles.recCard}>
                    <DishCard dish={rec.dish} />
                    {(rec.anti_repetition_note || rec.trend_badge) && (
                      <div className={styles.recMeta}>
                        {rec.trend_badge && (
                          <span className={styles.trendBadge}>{rec.trend_badge}</span>
                        )}
                        {rec.anti_repetition_note && (
                          <span className={styles.antiRepNote}>{rec.anti_repetition_note}</span>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              ))
            ) : (
              <div className={styles.emptyState}>
                <span style={{ fontSize: 48 }}>🔍</span>
                <h3>No recommendations yet</h3>
                <p>Complete your onboarding to get personalized suggestions!</p>
                <button className="btn btn-primary" onClick={() => router.push("/onboarding")}>
                  Start Onboarding →
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </>
  );
}
