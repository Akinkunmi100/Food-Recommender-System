import { type Dish } from "@/lib/api";
import DishCard from "./DishCard";
import styles from "./TrendingSection.module.css";

interface Props {
  dishes: Dish[];
  loading: boolean;
}

export default function TrendingSection({ dishes, loading }: Props) {
  return (
    <section className={styles.section}>
      <div className="container">
        <div className={styles.header}>
          <div>
            <h2 className={styles.title}>🔥 Trending Now</h2>
            <p className={styles.subtitle}>
              What Nigeria is cooking this week
            </p>
          </div>
        </div>

        <div className={styles.scroll}>
          {loading
            ? Array.from({ length: 4 }).map((_, i) => (
                <div key={i} className={styles.skeletonCard}>
                  <div className="skeleton" style={{ height: 180 }} />
                  <div style={{ padding: 16 }}>
                    <div className="skeleton" style={{ height: 20, width: "70%", marginBottom: 8 }} />
                    <div className="skeleton" style={{ height: 14, width: "50%" }} />
                  </div>
                </div>
              ))
            : dishes.map((dish) => (
                <DishCard key={dish.id} dish={dish} variant="trending" />
              ))}
        </div>
      </div>
    </section>
  );
}
