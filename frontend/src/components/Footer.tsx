import styles from "./Footer.module.css";

export default function Footer() {
  return (
    <footer className={styles.footer}>
      <div className={`container ${styles.inner}`}>
        <div className={styles.brand}>
          <div className={styles.logo}>
            <span>🍲</span>
            <span className={styles.logoText}>NaijaFood AI</span>
          </div>
          <p className={styles.tagline}>
            Culturally intelligent Nigerian food discovery, powered by AI.
          </p>
        </div>

        <div className={styles.links}>
          <div className={styles.column}>
            <h4>Product</h4>
            <a href="/#explore">Explore Dishes</a>
            <a href="/kitchen">My Kitchen</a>
            <a href="/trending">Trending</a>
          </div>
          <div className={styles.column}>
            <h4>Regions</h4>
            <a href="/#explore">Yoruba</a>
            <a href="/#explore">Igbo</a>
            <a href="/#explore">Hausa-Fulani</a>
            <a href="/#explore">Efik/Delta</a>
          </div>
          <div className={styles.column}>
            <h4>Company</h4>
            <a href="/about">About</a>
            <a href="/contact">Contact</a>
            <a href="/privacy">Privacy</a>
          </div>
        </div>

        <div className={styles.bottom}>
          <p>© 2026 NaijaFood AI. All rights reserved.</p>
        </div>
      </div>
    </footer>
  );
}
