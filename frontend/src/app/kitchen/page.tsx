"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  addPantryItem, deletePantryItem, getPantry, matchKitchen,
  type PantryItem, type Recommendation,
} from "@/lib/api";
import Navbar from "@/components/Navbar";
import DishCard from "@/components/DishCard";
import styles from "./page.module.css";
import { getAuthToken } from "@/lib/auth";

const QUICK_ADD = [
  "tomato", "onion", "palm oil", "rice", "garri", "yam",
  "chicken", "goat meat", "stockfish", "crayfish", "egusi",
  "scotch bonnet", "plantain", "beans", "okra", "ugu leaf",
];

export default function KitchenPage() {
  const router = useRouter();
  const [input, setInput] = useState("");
  const [ingredients, setIngredients] = useState<string[]>([]);
  const [results, setResults] = useState<Recommendation[]>([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [pantry, setPantry] = useState<Record<string, PantryItem>>({});

  useEffect(() => {
    const token = getAuthToken();
    if (!token) return;
    getPantry(token).then(items => {
      setIngredients(items.map(item => item.name));
      setPantry(Object.fromEntries(items.map(item => [item.name, item])));
    }).catch(() => undefined);
  }, []);

  const addIngredient = async (name: string) => {
    const normalized = name.trim().toLowerCase();
    if (normalized && !ingredients.includes(normalized)) {
      setIngredients([...ingredients, normalized]);
      const token = getAuthToken();
      if (token) {
        try {
          const saved = await addPantryItem(token, normalized);
          setPantry(current => ({ ...current, [normalized]: saved }));
        } catch {
          // The matcher remains usable if pantry persistence is unavailable.
        }
      }
    }
    setInput("");
  };

  const removeIngredient = async (name: string) => {
    setIngredients(ingredients.filter((i) => i !== name));
    const token = getAuthToken();
    const saved = pantry[name];
    if (token && saved) {
      await deletePantryItem(token, saved.id).catch(() => undefined);
      setPantry(current => {
        const next = { ...current };
        delete next[name];
        return next;
      });
    }
  };

  const handleSearch = async () => {
    if (ingredients.length === 0) return;
    setLoading(true);
    setSearched(true);

    const token = getAuthToken();
    if (!token) { router.push("/login"); return; }

    try {
      const matches = await matchKitchen(token, ingredients);
      setResults(matches);
    } catch {
      setResults([]);
    }
    setLoading(false);
  };

  return (
    <>
      <Navbar />
      <div className={styles.page}>
        <div className="container">
          <div className={styles.header}>
            <h1 className={styles.title}>🍳 What&apos;s In My Kitchen?</h1>
            <p className={styles.subtitle}>
              Your ingredients are saved here, then matched against dishes you can make
            </p>
          </div>

          {/* Input Area */}
          <div className={styles.inputArea}>
            <div className={styles.inputRow}>
              <input
                type="text"
                className="input"
                placeholder="Type an ingredient and press Enter..."
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter") void addIngredient(input); }}
              />
              <button className="btn btn-primary" onClick={() => void addIngredient(input)}>
                Add
              </button>
            </div>

            {/* Quick Add */}
            <div className={styles.quickAdd}>
              <span className={styles.quickLabel}>Quick add:</span>
              <div className={styles.quickTags}>
                {QUICK_ADD.filter(q => !ingredients.includes(q)).slice(0, 10).map((item) => (
                  <button
                    key={item}
                    className="tag"
                    onClick={() => void addIngredient(item)}
                  >
                    + {item}
                  </button>
                ))}
              </div>
            </div>

            {/* Selected Ingredients */}
            {ingredients.length > 0 && (
              <div className={styles.selected}>
                <span className={styles.selectedLabel}>
                  Your kitchen ({ingredients.length}):
                </span>
                <div className={styles.selectedTags}>
                  {ingredients.map((ing) => (
                    <button
                      key={ing}
                      className={`tag tag-active ${styles.selectedTag}`}
                      onClick={() => void removeIngredient(ing)}
                    >
                      {ing} ×
                    </button>
                  ))}
                </div>
                <button
                  className="btn btn-primary btn-lg"
                  onClick={handleSearch}
                  disabled={loading}
                  style={{ marginTop: 16 }}
                >
                  {loading ? "Searching..." : `Find Dishes with ${ingredients.length} Ingredients →`}
                </button>
              </div>
            )}
          </div>

          {/* Results */}
          {searched && (
            <div className={styles.results}>
              <h2 className={styles.resultsTitle}>
                {results.length > 0 ? `${results.length} Dishes You Can Make` : "No Matches Found"}
              </h2>

              {results.length > 0 ? (
                <div className={styles.resultsGrid}>
                  {results.map((rec, i) => (
                    <div key={rec.dish.id} className="animate-fade-in" style={{ animationDelay: `${i * 80}ms` }}>
                      <div className={styles.resultCard}>
                        <DishCard dish={rec.dish} />
                        <div className={styles.matchInfo}>
                          <div className={styles.matchBar}>
                            <div
                              className={styles.matchFill}
                              style={{ width: `${rec.match_percentage || 0}%` }}
                            />
                          </div>
                          <span className={styles.matchPct}>{rec.match_percentage}% match</span>
                          {rec.missing_ingredients && rec.missing_ingredients.length > 0 && (
                            <div className={styles.missing}>
                              <span>Missing: </span>
                              {rec.missing_ingredients.join(", ")}
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className={styles.emptyState}>
                  <span style={{ fontSize: 48 }}>🤔</span>
                  <p>Try adding more ingredients to find matching dishes.</p>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </>
  );
}
