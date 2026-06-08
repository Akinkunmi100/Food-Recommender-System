'use client';
import { useState, useEffect } from 'react';
import { getProfile, getVarietyScore, getWeeklyReport, getRepetitionAlerts,
  type UserProfile, type VarietyScoreData, type WeeklyReport, type RepetitionAlert } from '@/lib/api';
import Navbar from '@/components/Navbar';
import VarietyRing from '@/components/VarietyRing';
import Footer from '@/components/Footer';
import styles from './page.module.css';

export default function ProfilePage() {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [vs, setVs] = useState<VarietyScoreData | null>(null);
  const [report, setReport] = useState<WeeklyReport | null>(null);
  const [alerts, setAlerts] = useState<RepetitionAlert[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (!token) { setLoading(false); return; }
    Promise.all([
      getProfile(token).catch(() => null),
      getVarietyScore(token).catch(() => null),
      getWeeklyReport(token).catch(() => null),
      getRepetitionAlerts(token).catch(() => []),
    ]).then(([u, v, r, a]) => {
      setUser(u); setVs(v); setReport(r); setAlerts(a as RepetitionAlert[]);
    }).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className={styles.container}><Navbar /><div className={styles.loading}>Loading your profile...</div></div>;
  if (!user) return (
    <div className={styles.container}><Navbar />
      <div className={styles.loginPrompt}>
        <h2>🍲 Food Explorer Profile</h2>
        <p>Sign in to see your eating fingerprint and variety stats.</p>
        <a href="/login" className="btn-primary">Sign In</a>
      </div>
    </div>
  );

  return (
    <div className={styles.container}>
      <Navbar />
      <main className={styles.main}>
        <div className={styles.profileHeader}>
          <div className={styles.avatar}>{user.full_name?.[0]?.toUpperCase() || '🍲'}</div>
          <div>
            <h1>{user.full_name || 'Food Explorer'}</h1>
            <p className={styles.email}>{user.email}</p>
            <div className={styles.badges}>
              {user.is_premium && <span className={styles.premiumBadge}>⭐ Premium</span>}
              <span className={styles.gradientBadge}>{user.novelty_gradient.replace('_', ' ')}</span>
              {user.health_goal && <span className={styles.goalBadge}>{user.health_goal.replace('_', ' ')}</span>}
            </div>
          </div>
        </div>

        <div className={styles.statsGrid}>
          <div className={styles.varietyCard}>
            <h3>Variety Score</h3>
            {vs && <VarietyRing score={vs.current_score} rank={vs.rank_label} />}
            {vs?.score_history && vs.score_history.length > 0 && (
              <div className={styles.history}>
                <h4>Score History</h4>
                <div className={styles.historyBars}>
                  {vs.score_history.slice(-8).map((h, i) => (
                    <div key={i} className={styles.historyBar}>
                      <div className={styles.bar} style={{ height: `${h.score}%` }} />
                      <span className={styles.barLabel}>{h.score}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className={styles.reportCard}>
            <h3>📊 Weekly Report</h3>
            {report ? (
              <>
                <div className={styles.reportStats}>
                  <div className={styles.rStat}><span className={styles.rNum}>{report.total_meals_logged}</span><span>Meals</span></div>
                  <div className={styles.rStat}><span className={styles.rNum}>{report.unique_dishes_tried}</span><span>Unique</span></div>
                  <div className={styles.rStat}><span className={styles.rNum}>{report.diversity_ratio}%</span><span>Diversity</span></div>
                </div>
                <p className={styles.reportSummary}>{report.summary}</p>
              </>
            ) : <p className={styles.noData}>Log some meals to see your report!</p>}
          </div>
        </div>

        {alerts.length > 0 && (
          <div className={styles.alertSection}>
            <h3>⚠️ Repetition Alerts</h3>
            <div className={styles.alertGrid}>
              {alerts.map((a, i) => (
                <div key={i} className={styles.alertCard}>
                  <span className={styles.alertIcon}>
                    {a.type === 'dish' ? '🍽️' : a.type === 'category' ? '📋' : '🔧'}
                  </span>
                  <p>{a.message}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        <div className={styles.joined}>
          Member since {new Date(user.created_at).toLocaleDateString('en-GB', { month: 'long', year: 'numeric' })}
        </div>
      </main>
      <Footer />
    </div>
  );
}
