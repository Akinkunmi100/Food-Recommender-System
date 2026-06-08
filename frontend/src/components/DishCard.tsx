import { type Dish } from "@/lib/api";
import styles from "./DishCard.module.css";

interface Props {
  dish: Dish;
  variant?: "default" | "trending";
}

const regionLabels: Record<string, string> = {
  yoruba: "Yoruba",
  igbo: "Igbo",
  hausa_fulani: "Hausa-Fulani",
  efik_delta: "Efik/Delta",
  middle_belt: "Middle Belt",
  diaspora_adapted: "Diaspora",
};

const categoryEmoji: Record<string, string> = {
  soup: "🥘", stew: "🫕", rice_dish: "🍚", swallow: "🫓",
  porridge: "🥣", protein: "🍗", snack: "🥟", drink: "🥤", side: "🥗",
};

export default function DishCard({ dish, variant = "default" }: Props) {
  const trendBadge = dish.trend_status === "viral"
    ? { label: "🔥 Viral", className: styles.badgeViral }
    : dish.trend_status === "rising"
    ? { label: "📈 Rising", className: styles.badgeRising }
    : null;

  return (
    <div className={`${styles.card} ${variant === "trending" ? styles.trending : ""}`}>
      <div className={styles.imageArea}>
        <div className={styles.placeholder}>
          <span className={styles.emoji}>
            {categoryEmoji[dish.base_category] || "🍽️"}
          </span>
        </div>
        {trendBadge && (
          <span className={`badge ${trendBadge.className}`}>
            {trendBadge.label}
          </span>
        )}
      </div>

      <div className={styles.content}>
        <h3 className={styles.name}>{dish.name_english}</h3>

        <div className={styles.meta}>
          <span className="badge badge-region">
            {regionLabels[dish.region] || dish.region}
          </span>
          <span className={styles.category}>{dish.base_category.replace("_", " ")}</span>
        </div>

        {dish.calories_per_serving && (
          <div className={styles.nutrition}>
            <span>{dish.calories_per_serving} cal</span>
            {dish.protein_g && <span>{dish.protein_g}g protein</span>}
            {dish.carbs_g && <span>{dish.carbs_g}g carbs</span>}
          </div>
        )}

        <div className={styles.footer}>
          <span className={styles.difficulty}>
            {dish.difficulty === "easy" ? "⚡" : dish.difficulty === "medium" ? "👨‍🍳" : "🏆"}{" "}
            {dish.difficulty}
          </span>
          {dish.novelty_score && dish.novelty_score >= 4 && (
            <span className="badge badge-new">✨ Rare Find</span>
          )}
        </div>
      </div>
    </div>
  );
}
