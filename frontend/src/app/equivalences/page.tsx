"use client";

import { useEffect, useState } from "react";
import Footer from "@/components/Footer";
import Navbar from "@/components/Navbar";
import { getEquivalences, type Equivalence } from "@/lib/api";
import styles from "./page.module.css";

export default function EquivalencesPage() {
  const [items, setItems] = useState<Equivalence[]>([]);
  const [cuisine, setCuisine] = useState("");
  const [loading, setLoading] = useState(true);

  async function load(filter?: string) {
    setLoading(true);
    try {
      setItems(await getEquivalences(filter || undefined));
    } catch {
      setItems([]);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, []);

  return (
    <>
      <Navbar />
      <main className={styles.main}>
        <div className="container">
          <header className={styles.header}>
            <h1>Nigerian Food Equivalence Explorer</h1>
            <p>Discover familiar international dishes through Nigerian food culture.</p>
          </header>
          <form className={styles.filter} onSubmit={event => {
            event.preventDefault();
            void load(cuisine);
          }}>
            <input
              className="input"
              value={cuisine}
              onChange={event => setCuisine(event.target.value)}
              placeholder="Filter by cuisine, e.g. Spanish"
            />
            <button className="btn btn-primary" type="submit">Explore</button>
          </form>
          {loading ? <p className={styles.state}>Loading equivalences...</p> : (
            <div className={styles.grid}>
              {items.map(item => (
                <article className={styles.card} key={item.id}>
                  <span className={styles.cuisine}>{item.international_cuisine}</span>
                  <h2>{item.nigerian_dish_name}</h2>
                  <p className={styles.match}>Similar to {item.international_dish_name}</p>
                  <p>{item.similarity_basis}</p>
                  <span className={styles.confidence}>{item.confidence} match</span>
                </article>
              ))}
            </div>
          )}
        </div>
      </main>
      <Footer />
    </>
  );
}
