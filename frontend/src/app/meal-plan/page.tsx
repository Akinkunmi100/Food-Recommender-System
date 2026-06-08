'use client';
import { useState, useEffect } from 'react';
import { getMealPlan, type MealPlanData, type MealPlanItem } from '@/lib/api';
import Navbar from '@/components/Navbar';
import Footer from '@/components/Footer';
import styles from './page.module.css';

const SLOT_EMOJI: Record<string, string> = { breakfast: '🌅', lunch: '☀️', dinner: '🌙' };
const CAT_EMOJI: Record<string, string> = {
  soup: '🥘', stew: '🫕', rice_dish: '🍚', swallow: '🫓',
  porridge: '🥣', protein: '🍗', snack: '🥟', drink: '🥤',
};

export default function MealPlanPage() {
  const [plan, setPlan] = useState<MealPlanData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (!token) { setError('Sign in to create a meal plan'); setLoading(false); return; }
    getMealPlan(token).then(setPlan).catch(e => setError(e.message)).finally(() => setLoading(false));
  }, []);

  function regenerate() {
    setLoading(true);
    const token = localStorage.getItem('token') || '';
    getMealPlan(token).then(setPlan).catch(e => setError(e.message)).finally(() => setLoading(false));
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
          <button className="btn-primary" onClick={regenerate}>🔄 Regenerate</button>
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
