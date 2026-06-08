import { type Dish } from "@/lib/api";
import DishCard from "./DishCard";
import styles from "./DishGrid.module.css";

interface Props {
  dishes: Dish[];
  loading: boolean;
}

export default function DishGrid({ dishes, loading }: Props) {
  if (loading) {
    return (
      <div className={styles.grid}>
        {Array.from({ length: 8 }).map((_, i) => (
          <div key={i} className={styles.skeletonCard}>
            <div className="skeleton" style={{ height: 180 }} />
            <div style={{ padding: 16 }}>
              <div className="skeleton" style={{ height: 20, width: "70%", marginBottom: 8 }} />
              <div className="skeleton" style={{ height: 14, width: "50%", marginBottom: 12 }} />
              <div className="skeleton" style={{ height: 12, width: "80%" }} />
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (!dishes.length) {
    return (
      <div className={styles.empty}>
        <span style={{ fontSize: 48 }}>🍽️</span>
        <h3>No dishes found</h3>
        <p>Try selecting a different region or clearing your filters.</p>
      </div>
    );
  }

  return (
    <div className={styles.grid}>
      {dishes.map((dish, i) => (
        <div key={dish.id} className="animate-fade-in" style={{ animationDelay: `${i * 50}ms` }}>
          <DishCard dish={dish} />
        </div>
      ))}
    </div>
  );
}
