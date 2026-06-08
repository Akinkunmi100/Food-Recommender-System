'use client';
import { useState } from 'react';
import { submitRecipe, type CommunityRecipe } from '@/lib/api';
import Navbar from '@/components/Navbar';
import Footer from '@/components/Footer';
import styles from './page.module.css';
import { getAuthToken } from '@/lib/auth';
import { useRouter } from 'next/navigation';

const REGIONS = ['yoruba', 'igbo', 'hausa_fulani', 'efik_delta', 'middle_belt', 'diaspora_adapted'];
const CATEGORIES = ['soup', 'stew', 'rice_dish', 'swallow', 'porridge', 'protein', 'snack', 'drink'];
const METHODS = ['boiling', 'frying', 'grilling', 'steaming', 'roasting', 'one-pot', 'baking', 'smoking'];

export default function CommunityPage() {
  const router = useRouter();
  const [step, setStep] = useState(1);
  const [submitted, setSubmitted] = useState(false);
  const [recipe, setRecipe] = useState<CommunityRecipe>({
    name_english: '', region: 'yoruba', meal_timings: ['lunch'],
    cooking_methods: [], base_category: 'soup', difficulty: 'medium',
    description: '', ingredients: [], instructions: [],
  });
  const [ingredientInput, setIngredientInput] = useState('');
  const [stepInput, setStepInput] = useState('');

  function toggleArray(field: keyof CommunityRecipe, val: string) {
    const arr = recipe[field] as string[];
    setRecipe({ ...recipe, [field]: arr.includes(val) ? arr.filter(v => v !== val) : [...arr, val] });
  }

  function addIngredient() {
    if (ingredientInput.trim()) {
      setRecipe({ ...recipe, ingredients: [...recipe.ingredients, ingredientInput.trim()] });
      setIngredientInput('');
    }
  }

  function addStep() {
    if (stepInput.trim()) {
      setRecipe({ ...recipe, instructions: [...recipe.instructions, stepInput.trim()] });
      setStepInput('');
    }
  }

  async function handleSubmit() {
    const token = getAuthToken();
    if (!token) { router.push('/login'); return; }
    try {
      await submitRecipe(token, recipe);
      setSubmitted(true);
    } catch { /* silent */ }
  }

  if (submitted) return (
    <div className={styles.container}><Navbar />
      <div className={styles.success}>
        <span style={{ fontSize: '3rem' }}>🎉</span>
        <h2>Recipe Submitted!</h2>
        <p>Thank you! Your recipe is under review and will be added once approved.</p>
        <button className="btn-primary" onClick={() => { setSubmitted(false); setStep(1); setRecipe({ name_english: '', region: 'yoruba', meal_timings: ['lunch'], cooking_methods: [], base_category: 'soup', difficulty: 'medium', description: '', ingredients: [], instructions: [] }); }}>
          Submit Another
        </button>
      </div>
    </div>
  );

  return (
    <div className={styles.container}>
      <Navbar />
      <main className={styles.main}>
        <h1>🍳 Share Your Recipe</h1>
        <p className={styles.subtitle}>Contribute to Nigeria&apos;s largest food database</p>

        <div className={styles.progress}>
          {[1, 2, 3].map(s => (
            <div key={s} className={`${styles.progressDot} ${step >= s ? styles.dotActive : ''}`} />
          ))}
        </div>

        {step === 1 && (
          <div className={styles.stepCard}>
            <h3>Basic Info</h3>
            <input className={styles.input} placeholder="Dish name (English)" value={recipe.name_english}
              onChange={e => setRecipe({ ...recipe, name_english: e.target.value })} />
            <textarea className={styles.textarea} placeholder="Description..." value={recipe.description}
              onChange={e => setRecipe({ ...recipe, description: e.target.value })} />
            <label className={styles.label}>Region</label>
            <div className={styles.optionGrid}>
              {REGIONS.map(r => (
                <button key={r} className={`${styles.option} ${recipe.region === r ? styles.optionActive : ''}`}
                  onClick={() => setRecipe({ ...recipe, region: r })}>{r.replace('_', ' ')}</button>
              ))}
            </div>
            <label className={styles.label}>Category</label>
            <div className={styles.optionGrid}>
              {CATEGORIES.map(c => (
                <button key={c} className={`${styles.option} ${recipe.base_category === c ? styles.optionActive : ''}`}
                  onClick={() => setRecipe({ ...recipe, base_category: c })}>{c.replace('_', ' ')}</button>
              ))}
            </div>
            <button className="btn-primary" onClick={() => setStep(2)} disabled={!recipe.name_english}>Next →</button>
          </div>
        )}

        {step === 2 && (
          <div className={styles.stepCard}>
            <h3>Ingredients & Method</h3>
            <label className={styles.label}>Cooking Methods</label>
            <div className={styles.optionGrid}>
              {METHODS.map(m => (
                <button key={m} className={`${styles.option} ${recipe.cooking_methods.includes(m) ? styles.optionActive : ''}`}
                  onClick={() => toggleArray('cooking_methods', m)}>{m}</button>
              ))}
            </div>
            <label className={styles.label}>Ingredients</label>
            <div className={styles.inputRow}>
              <input className={styles.input} placeholder="Add ingredient..." value={ingredientInput}
                onChange={e => setIngredientInput(e.target.value)} onKeyDown={e => e.key === 'Enter' && addIngredient()} />
              <button className={styles.addBtn} onClick={addIngredient}>+</button>
            </div>
            <div className={styles.tagList}>
              {recipe.ingredients.map((ing, i) => (
                <span key={i} className={styles.tag}>{ing}
                  <button onClick={() => setRecipe({ ...recipe, ingredients: recipe.ingredients.filter((_, j) => j !== i) })}>×</button>
                </span>
              ))}
            </div>
            <div className={styles.btnRow}>
              <button className={styles.backBtn} onClick={() => setStep(1)}>← Back</button>
              <button className="btn-primary" onClick={() => setStep(3)} disabled={!recipe.ingredients.length}>Next →</button>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className={styles.stepCard}>
            <h3>Instructions</h3>
            <div className={styles.inputRow}>
              <input className={styles.input} placeholder="Add a step..." value={stepInput}
                onChange={e => setStepInput(e.target.value)} onKeyDown={e => e.key === 'Enter' && addStep()} />
              <button className={styles.addBtn} onClick={addStep}>+</button>
            </div>
            <ol className={styles.stepsList}>
              {recipe.instructions.map((s, i) => (
                <li key={i}>{s}
                  <button className={styles.removeBtn} onClick={() => setRecipe({ ...recipe, instructions: recipe.instructions.filter((_, j) => j !== i) })}>×</button>
                </li>
              ))}
            </ol>
            <label className={styles.label}>Difficulty</label>
            <div className={styles.optionGrid}>
              {['easy', 'medium', 'advanced'].map(d => (
                <button key={d} className={`${styles.option} ${recipe.difficulty === d ? styles.optionActive : ''}`}
                  onClick={() => setRecipe({ ...recipe, difficulty: d })}>{d}</button>
              ))}
            </div>
            <div className={styles.btnRow}>
              <button className={styles.backBtn} onClick={() => setStep(2)}>← Back</button>
              <button className="btn-primary" onClick={handleSubmit}>🍳 Submit Recipe</button>
            </div>
          </div>
        )}
      </main>
      <Footer />
    </div>
  );
}
