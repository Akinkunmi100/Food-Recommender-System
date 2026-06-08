'use client';
import { useState, useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { getDishDetail, generateRecipe, submitFeedback, logInteraction, type DishDetail, type RecipeData } from '@/lib/api';
import Navbar from '@/components/Navbar';
import Footer from '@/components/Footer';
import styles from './page.module.css';

export default function DishDetailPage() {
  const params = useParams();
  const router = useRouter();
  const id = params?.id as string;

  const [dish, setDish] = useState<DishDetail | null>(null);
  const [recipe, setRecipe] = useState<RecipeData | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadingRecipe, setLoadingRecipe] = useState(false);
  const [token, setToken] = useState<string | null>(null);

  useEffect(() => {
    const t = localStorage.getItem('token');
    setToken(t);
    if (!id) return;

    // Log the view
    if (t) logInteraction(t, { dish_id: id, interaction_type: 'viewed' }).catch(() => {});

    getDishDetail(id)
      .then(d => {
        setDish(d);
        if (d.instructions) {
          setRecipe({ steps: d.instructions.map((inst: any) => ({ step: inst.step, instruction: inst.text })), prep_time: d.prep_time_minutes, cook_time: d.cook_time_minutes });
        }
      })
      .catch((e) => {
        alert(e.message);
        router.push('/');
      })
      .finally(() => setLoading(false));
  }, [id, router]);

  async function handleGenerateRecipe() {
    if (!token || !dish) return;
    setLoadingRecipe(true);
    try {
      const result = await generateRecipe(token, dish.name_english, dish.region, []);
      setRecipe(result);
    } catch (e: unknown) {
      alert('Failed to generate recipe');
    }
    setLoadingRecipe(false);
  }

  async function handleFeedback(type: string) {
    if (!token || !dish) return;
    try {
      const res = await submitFeedback(token, type, dish.id);
      alert(res.message);
    } catch {
      alert('Failed to submit feedback');
    }
  }

  if (loading) return <div className={styles.container}><Navbar /><div className={styles.loading}>Loading dish...</div></div>;
  if (!dish) return null;

  const nativeName = dish.name_yoruba || dish.name_igbo || dish.name_hausa;

  return (
    <div className={styles.container}>
      <Navbar />
      <main className={styles.main}>
        <button className={styles.backBtn} onClick={() => router.back()}>← Back</button>
        
        <div className={styles.header}>
          <div className={styles.titleArea}>
            <h1>{dish.name_english}</h1>
            {nativeName && <h2 className={styles.nativeName}>{nativeName}</h2>}
            <div className={styles.tags}>
              <span className={styles.tag}>{dish.region.replace('_', ' ')}</span>
              <span className={styles.tag}>{dish.base_category.replace('_', ' ')}</span>
              <span className={`${styles.tag} ${styles.difficulty}`}>{dish.difficulty}</span>
              {dish.is_verified && <span className={styles.verifiedTag}>✓ Verified</span>}
            </div>
          </div>

          <div className={styles.actions}>
            <button className={styles.actionBtn} onClick={() => token && logInteraction(token, { dish_id: dish.id, interaction_type: 'saved' }).then(() => alert('Saved!')).catch(()=>alert('Login required'))}>
              ❤️ Save
            </button>
            <button className={styles.actionBtn} onClick={() => token && logInteraction(token, { dish_id: dish.id, interaction_type: 'cooked' }).then(() => alert('Cooked logged!')).catch(()=>alert('Login required'))}>
              🍳 I Cooked This
            </button>
          </div>
        </div>

        {dish.description && <p className={styles.desc}>{dish.description}</p>}

        <div className={styles.nutritionGrid}>
          {dish.calories_per_serving && <div className={styles.nutStat}><span className={styles.nVal}>{dish.calories_per_serving}</span><span className={styles.nLabel}>Calories</span></div>}
          {dish.protein_g && <div className={styles.nutStat}><span className={styles.nVal}>{dish.protein_g}g</span><span className={styles.nLabel}>Protein</span></div>}
          {dish.carbs_g && <div className={styles.nutStat}><span className={styles.nVal}>{dish.carbs_g}g</span><span className={styles.nLabel}>Carbs</span></div>}
          {dish.fat_g && <div className={styles.nutStat}><span className={styles.nVal}>{dish.fat_g}g</span><span className={styles.nLabel}>Fat</span></div>}
        </div>

        <div className={styles.feedbackSection}>
          <p>Thoughts on this suggestion?</p>
          <div className={styles.feedbackBtns}>
            <button onClick={() => handleFeedback('perfect')}>👍 Perfect</button>
            <button onClick={() => handleFeedback('too_similar')}>🔄 Too Similar</button>
            <button onClick={() => handleFeedback('surprise_me')}>🎲 Surprise Me</button>
            <button onClick={() => handleFeedback('bored')}>🥱 Bored</button>
          </div>
        </div>

        <div className={styles.recipeSection}>
          <div className={styles.recipeHeader}>
            <h3>AI Cooking Instructions</h3>
            {!recipe && token && (
              <button 
                className="btn-primary" 
                onClick={handleGenerateRecipe}
                disabled={loadingRecipe}
              >
                {loadingRecipe ? 'Generating...' : '🤖 Generate Recipe'}
              </button>
            )}
            {!recipe && !token && <span className={styles.loginReq}>Sign in to generate recipe</span>}
          </div>

          {recipe && (
            <div className={styles.recipeContent}>
              <div className={styles.recipeMeta}>
                {recipe.prep_time && <span>⏱️ Prep: {recipe.prep_time}m</span>}
                {recipe.cook_time && <span>🔥 Cook: {recipe.cook_time}m</span>}
              </div>
              
              <ol className={styles.steps}>
                {recipe.steps.map((s, i) => (
                  <li key={i}>
                    <p className={styles.stepText}>{s.instruction}</p>
                    {s.tip && <p className={styles.stepTip}>💡 Tip: {s.tip}</p>}
                  </li>
                ))}
              </ol>

              {recipe.chef_notes && (
                <div className={styles.chefNotes}>
                  <h4>👨🏾‍🍳 Chef&apos;s Notes</h4>
                  <p>{recipe.chef_notes}</p>
                </div>
              )}
            </div>
          )}
        </div>
      </main>
      <Footer />
    </div>
  );
}
