import styles from "./Footer.module.css";
import Link from "next/link";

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
            <Link href="/#explore">Explore Dishes</Link>
            <Link href="/kitchen">My Kitchen</Link>
            <Link href="/meal-plan">Meal Planner</Link>
            <Link href="/equivalences">Equivalences</Link>
          </div>
          <div className={styles.column}>
            <h4>Regions</h4>
            <Link href="/#explore">Yoruba</Link>
            <Link href="/#explore">Igbo</Link>
            <Link href="/#explore">Hausa-Fulani</Link>
            <Link href="/#explore">Efik/Delta</Link>
          </div>
          <div className={styles.column}>
            <h4>Company</h4>
            <Link href="/">About</Link>
            <Link href="/">Contact</Link>
            <Link href="/">Privacy</Link>
          </div>
        </div>

        <div className={styles.bottom}>
          <p>© 2026 NaijaFood AI. All rights reserved.</p>
        </div>
      </div>
    </footer>
  );
}
