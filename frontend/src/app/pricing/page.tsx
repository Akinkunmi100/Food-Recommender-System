'use client';
import { useState, useEffect } from 'react';
import { getPlans, subscribe, type PlanDetails } from '@/lib/api';
import Navbar from '@/components/Navbar';
import Footer from '@/components/Footer';
import styles from './page.module.css';
import { getAuthToken } from '@/lib/auth';
import { useRouter } from 'next/navigation';

export default function PricingPage() {
  const router = useRouter();
  const [plans, setPlans] = useState<Record<string, PlanDetails>>({});
  const [loading, setLoading] = useState(true);
  const [country, setCountry] = useState('NG');

  useEffect(() => {
    getPlans().then(setPlans).catch(() => {}).finally(() => setLoading(false));
  }, []);

  async function handleSubscribe(planKey: string) {
    const token = getAuthToken();
    if (!token) { router.push('/login'); return; }
    try {
      const result = await subscribe(token, planKey, country, window.location.origin + '/pricing');
      const url = result.authorization_url || result.checkout_url;
      if (url) window.location.assign(url);
    } catch (e: unknown) {
      alert(e instanceof Error ? e.message : 'Payment failed');
    }
  }

  const planOrder = ['free', 'premium', 'diaspora'];

  return (
    <div className={styles.container}>
      <Navbar />
      <main className={styles.main}>
        <h1>Choose Your Plan</h1>
        <p className={styles.subtitle}>Unlock the full power of NaijaFood AI</p>

        <div className={styles.countryToggle}>
          <button className={country === 'NG' ? styles.active : ''} onClick={() => setCountry('NG')}>🇳🇬 Nigeria</button>
          <button className={country !== 'NG' ? styles.active : ''} onClick={() => setCountry('US')}>🌍 International</button>
        </div>

        {loading ? (
          <div className={styles.loading}>Loading plans...</div>
        ) : (
          <div className={styles.planGrid}>
            {planOrder.map(key => {
              const plan = plans[key];
              if (!plan) return null;
              const isPremium = key === 'premium';
              const isDiaspora = key === 'diaspora';
              const price = country === 'NG' ? `₦${plan.price_ngn.toLocaleString()}` : `$${plan.price_usd}`;
              return (
                <div key={key} className={`${styles.planCard} ${isPremium ? styles.featured : ''}`}>
                  {isPremium && <div className={styles.popularBadge}>🔥 Most Popular</div>}
                  <h2>{plan.name}</h2>
                  <div className={styles.price}>
                    <span className={styles.amount}>{key === 'free' ? 'Free' : price}</span>
                    {key !== 'free' && <span className={styles.period}>/month</span>}
                  </div>
                  <ul className={styles.features}>
                    {plan.features.map((f, i) => (
                      <li key={i}><span className={styles.check}>✓</span> {f}</li>
                    ))}
                  </ul>
                  <button
                    className={`${styles.subscribeBtn} ${isPremium ? styles.primaryBtn : ''}`}
                    onClick={() => key !== 'free' && handleSubscribe(key)}
                    disabled={key === 'free'}>
                    {key === 'free' ? 'Current Plan' : isDiaspora ? 'Get Diaspora' : 'Go Premium'}
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </main>
      <Footer />
    </div>
  );
}
