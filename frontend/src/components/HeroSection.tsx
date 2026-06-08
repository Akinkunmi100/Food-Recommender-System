import styles from "./HeroSection.module.css";

export default function HeroSection() {
  return (
    <section className={styles.hero}>
      <div className={styles.glow} />
      <div className={`container ${styles.content}`}>
        <div className={styles.badge}>
          <span>🔥</span> AI-Powered Nigerian Food Discovery
        </div>
        <h1 className={styles.title}>
          Discover Your Next
          <span className={styles.highlight}> Favorite Meal</span>
        </h1>
        <p className={styles.subtitle}>
          65+ authentic Nigerian dishes across 6 regions. Personalized to your
          taste, medical needs, and kitchen inventory — with built-in variety
          tracking so you never eat the same thing twice.
        </p>
        <div className={styles.actions}>
          <a href="/login" className="btn btn-primary btn-lg">
            Start Exploring →
          </a>
          <a href="#explore" className="btn btn-secondary btn-lg">
            Browse Dishes
          </a>
        </div>
        <div className={styles.stats}>
          <div className={styles.stat}>
            <span className={styles.statNumber}>65+</span>
            <span className={styles.statLabel}>Dishes</span>
          </div>
          <div className={styles.stat}>
            <span className={styles.statNumber}>6</span>
            <span className={styles.statLabel}>Regions</span>
          </div>
          <div className={styles.stat}>
            <span className={styles.statNumber}>75+</span>
            <span className={styles.statLabel}>Ingredients</span>
          </div>
          <div className={styles.stat}>
            <span className={styles.statNumber}>23</span>
            <span className={styles.statLabel}>International Pairings</span>
          </div>
        </div>
      </div>
    </section>
  );
}
