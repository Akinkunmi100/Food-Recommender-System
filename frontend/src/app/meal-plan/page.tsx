'use client';
import { useState, useEffect } from 'react';
import { buildShoppingList, getMealPlan, saveMealPlan, type MealPlanData, type ShoppingList } from '@/lib/api';
import Navbar from '@/components/Navbar';
import Footer from '@/components/Footer';
import styles from './page.module.css';
import { getAuthToken } from '@/lib/auth';

const SLOT_EMOJI: Record<string, string> = { breakfast: '🌅', lunch: '☀️', dinner: '🌙' };
const CAT_EMOJI: Record<string, string> = {
  soup: '🥘', stew: '🫕', rice_dish: '🍚', swallow: '🫓',
  porridge: '🥣', protein: '🍗', snack: '🥟', drink: '🥤',
};

export default function MealPlanPage() {
  const [plan, setPlan] = useState<MealPlanData | null>(null);
  const [token] = useState<string | null>(() => getAuthToken());
  const [loading, setLoading] = useState(() => Boolean(token));
  const [error, setError] = useState(() => token ? '' : 'Sign in to create a meal plan');
  const [saveStatus, setSaveStatus] = useState('');
  const [shoppingList, setShoppingList] = useState<ShoppingList | null>(null);

  useEffect(() => {
    if (!token) return;
    getMealPlan(token).then(setPlan).catch(e => setError(e.message)).finally(() => setLoading(false));
  }, [token]);

  function regenerate() {
    setLoading(true);
    if (!token) return;
    getMealPlan(token).then(setPlan).catch(e => setError(e.message)).finally(() => setLoading(false));
  }

  async function saveCurrentPlan() {
    if (!token || !plan) return;
    setSaveStatus('Saving...');
    try {
      await saveMealPlan(token, `Meal plan ${new Date().toLocaleDateString()}`, plan);
      setSaveStatus('Saved');
    } catch (e) {
      setSaveStatus(e instanceof Error ? e.message : 'Could not save plan');
    }
  }

  async function createShoppingList() {
    if (!token || !plan) return;
    try {
      setShoppingList(await buildShoppingList(token, plan.plan.map(meal => meal.dish_id)));
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not build shopping list');
    }
  }

  if (loading) return <div className={styles.container}><Navbar /><div className={styles.loading}>Generating your meal plan...</div></div>;
  if (error) return <div className={styles.container}><Navbar /><div className={styles.error}>{error}</div></div>;
  if (!plan) return null;

  const days = [...new Set(plan.plan.map(p => p.day))];
  const m = plan.variety_metrics;

  return (
    <div className={styles.container}>
      <Navbar />
      <main className={styles.main}>
        <div className={styles.header}>
          <div>
            <h1>🗓️ Your Meal Plan</h1>
            <p className={styles.subtitle}>Auto-diversified for maximum variety</p>
          </div>
          <div className={styles.actions}>
            <button className="btn btn-secondary" onClick={saveCurrentPlan}>Save plan</button>
            <button className="btn btn-secondary" onClick={createShoppingList}>Shopping list</button>
            <button className="btn-primary" onClick={regenerate}>🔄 Regenerate</button>
            {saveStatus && <span className={styles.saveStatus}>{saveStatus}</span>}
          </div>
        </div>

        {plan.ai_summary && <div className={styles.aiSummary}>✨ {plan.ai_summary}</div>}

        <div className={styles.metrics}>
          <div className={styles.metric}><span className={styles.metricValue}>{m.unique_dishes}</span><span className={styles.metricLabel}>Unique Dishes</span></div>
          <div className={styles.metric}><span className={styles.metricValue}>{m.unique_regions}</span><span className={styles.metricLabel}>Regions</span></div>
          <div className={styles.metric}><span className={styles.metricValue}>{m.unique_categories}</span><span className={styles.metricLabel}>Categories</span></div>
          <div className={styles.metric}><span className={styles.metricValue}>{m.new_discoveries}</span><span className={styles.metricLabel}>New Dishes</span></div>
        </div>

        {plan.warnings.length > 0 && (
          <div className={styles.warnings}>{plan.warnings.map((w, i) => <p key={i}>⚠️ {w}</p>)}</div>
        )}

        {shoppingList && (
          <section className={styles.shoppingList}>
            <h2>Shopping List</h2>
            <p>Ingredients already in your pantry have been excluded.</p>
            <div className={styles.shoppingGrid}>
              {shoppingList.items.map(item => (
                <label key={item.name} className={styles.shoppingItem}>
                  <input type="checkbox" />
                  <span>{item.name}{item.quantity_grams ? ` (${item.quantity_grams}g)` : ''}</span>
                </label>
              ))}
            </div>
          </section>
        )}

        <div className={styles.calendar}>
          {days.map(day => {
            const dayMeals = plan.plan.filter(p => p.day === day);
            return (
              <div key={day} className={styles.dayColumn}>
                <h3 className={styles.dayName}>{day}</h3>
                {dayMeals.map((meal, i) => (
                  <div key={i} className={`${styles.mealCard} ${meal.is_new ? styles.newMeal : ''}`}>
                    <div className={styles.slotBadge}>{SLOT_EMOJI[meal.slot] || '🍽️'} {meal.slot}</div>
                    <div className={styles.mealEmoji}>{CAT_EMOJI[meal.category] || '🍽️'}</div>
                    <h4 className={styles.mealName}>{meal.dish_name}</h4>
                    <div className={styles.mealMeta}>
                      <span className={styles.regionTag}>{meal.region.replace('_', ' ')}</span>
                      {meal.calories && <span className={styles.calBadge}>{meal.calories} cal</span>}
                    </div>
                    {meal.is_new && <span className={styles.newBadge}>✨ New</span>}
                  </div>
                ))}
              </div>
            );
          })}
        </div>
      </main>
      <Footer />
    </div>
  );
}
