"use client";

import Link from "next/link";
import { useState } from "react";
import styles from "./Navbar.module.css";

export default function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <nav className={styles.navbar}>
      <div className={`container ${styles.inner}`}>
        <Link href="/" className={styles.logo}>
          <span className={styles.logoIcon}>🍲</span>
          <span className={styles.logoText}>NaijaFood</span>
          <span className={styles.logoBadge}>AI</span>
        </Link>

        <div className={`${styles.links} ${menuOpen ? styles.open : ""}`}>
          <Link href="/#explore" className={styles.link}>Explore</Link>
          <Link href="/kitchen" className={styles.link}>My Kitchen</Link>
          <Link href="/meal-plan" className={styles.link}>Meal Plan</Link>
          <Link href="/equivalences" className={styles.link}>Equivalences</Link>
          <Link href="/login" className="btn btn-primary btn-sm">Get Started</Link>
        </div>

        <button
          className={styles.hamburger}
          onClick={() => setMenuOpen(!menuOpen)}
          aria-label="Toggle menu"
        >
          <span />
          <span />
          <span />
        </button>
      </div>
    </nav>
  );
}
