'use client';
import { useState } from 'react';
import { getSubstitutions, getAfricanStores, type SubstitutionResult, type Store } from '@/lib/api';
import Navbar from '@/components/Navbar';
import Footer from '@/components/Footer';
import styles from './page.module.css';

const COUNTRIES = [
  { code: 'UK', flag: '🇬🇧', name: 'United Kingdom' },
  { code: 'US', flag: '🇺🇸', name: 'United States' },
  { code: 'CA', flag: '🇨🇦', name: 'Canada' },
];

const COMMON_INGREDIENTS = [
  'ugu', 'ewedu', 'stockfish', 'crayfish', 'palm oil', 'garri',
  'scotch bonnet', 'tatashe', 'dawadawa', 'bitter leaf', 'scent leaf',
  'cameroon pepper', 'ehuru', 'uziza', 'cassava flour', 'ponmo',
];

export default function DiasporaPage() {
  const [country, setCountry] = useState('UK');
  const [selected, setSelected] = useState<string[]>([]);
  const [input, setInput] = useState('');
  const [result, setResult] = useState<SubstitutionResult | null>(null);
  const [stores, setStores] = useState<Store[]>([]);
  const [loading, setLoading] = useState(false);
  const [tab, setTab] = useState<'substitutes' | 'stores'>('substitutes');

  function toggleIngredient(ing: string) {
    setSelected(prev => prev.includes(ing) ? prev.filter(i => i !== ing) : [...prev, ing]);
  }

  function addCustom() {
    if (input.trim() && !selected.includes(input.trim())) {
      setSelected(prev => [...prev, input.trim()]);
      setInput('');
    }
  }

  async function search() {
    if (!selected.length) return;
    setLoading(true);
    try {
      const [subs, storeData] = await Promise.all([
        getSubstitutions(selected, country),
        getAfricanStores(country),
      ]);
      setResult(subs);
      setStores(storeData.stores);
    } catch { /* silent */ }
    setLoading(false);
  }

  return (
    <div className={styles.container}>
      <Navbar />
      <main className={styles.main}>
        <h1>🌍 Diaspora Kitchen</h1>
        <p className={styles.subtitle}>Find substitutes for Nigerian ingredients abroad</p>

        <div className={styles.countryPicker}>
          {COUNTRIES.map(c => (
            <button key={c.code} className={`${styles.countryBtn} ${country === c.code ? styles.active : ''}`}
              onClick={() => setCountry(c.code)}>{c.flag} {c.name}</button>
          ))}
        </div>

        <div className={styles.section}>
          <h3>Select ingredients you need substitutes for:</h3>
          <div className={styles.tagGrid}>
            {COMMON_INGREDIENTS.map(ing => (
              <button key={ing} className={`${styles.tag} ${selected.includes(ing) ? styles.tagActive : ''}`}
                onClick={() => toggleIngredient(ing)}>{ing}</button>
            ))}
          </div>
          <div className={styles.inputRow}>
            <input className={styles.input} placeholder="Or type an ingredient..."
              value={input} onChange={e => setInput(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && addCustom()} />
            <button className="btn-primary" onClick={search} disabled={loading || !selected.length}>
              {loading ? 'Searching...' : `Find Substitutes (${selected.length})`}
            </button>
          </div>
        </div>

        {result && (
          <>
            <div className={styles.tabs}>
              <button className={`${styles.tabBtn} ${tab === 'substitutes' ? styles.tabActive : ''}`}
                onClick={() => setTab('substitutes')}>🔄 Substitutes ({result.substitutions.length})</button>
              <button className={`${styles.tabBtn} ${tab === 'stores' ? styles.tabActive : ''}`}
                onClick={() => setTab('stores')}>🏪 Where to Buy ({stores.length})</button>
            </div>

            {tab === 'substitutes' && (
              <div className={styles.results}>
                {result.substitutions.map((sub, i) => (
                  <div key={i} className={styles.subCard}>
                    <div className={styles.subHeader}>
                      <span className={styles.original}>{sub.original}</span>
                      <span className={styles.arrow}>→</span>
                      <div className={styles.alternatives}>
                        {sub.substitutes.map((alt, j) => (
                          <span key={j} className={styles.altBadge}>{alt}</span>
                        ))}
                      </div>
                    </div>
                    {sub.notes && <p className={styles.notes}>💡 {sub.notes}</p>}
                    <div className={styles.countries}>
                      {sub.available_countries.filter(c => c !== 'notes').map(c => (
                        <span key={c} className={styles.countryTag}>{c}</span>
                      ))}
                    </div>
                  </div>
                ))}
                {result.no_substitute_needed.length > 0 && (
                  <div className={styles.noSubNeeded}>
                    <h4>✅ No substitute needed:</h4>
                    <p>{result.no_substitute_needed.join(', ')}</p>
                  </div>
                )}
              </div>
            )}

            {tab === 'stores' && (
              <div className={styles.storeGrid}>
                {stores.map((store, i) => (
                  <div key={i} className={styles.storeCard}>
                    <h4>{store.name}</h4>
                    <p className={styles.storeCity}>📍 {store.city}{store.area ? `, ${store.area}` : ''}</p>
                    <span className={`${styles.storeType} ${store.type === 'online' ? styles.online : ''}`}>
                      {store.type === 'online' ? '🌐 Online' : '🏬 Physical'}
                    </span>
                    {store.url && <a href={store.url} target="_blank" rel="noopener" className={styles.storeLink}>Visit →</a>}
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </main>
      <Footer />
    </div>
  );
}
