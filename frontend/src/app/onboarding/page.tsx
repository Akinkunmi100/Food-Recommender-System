"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { completeOnboarding } from "@/lib/api";
import styles from "./page.module.css";
import { getAuthToken } from "@/lib/auth";

const STEPS = [
  {
    id: "health_goal",
    title: "What's your primary health goal?",
    emoji: "🎯",
    options: [
      { value: "eat_healthier", label: "Eat Healthier", emoji: "🥗" },
      { value: "lose_weight", label: "Lose Weight", emoji: "⚖️" },
      { value: "manage_condition", label: "Manage a Condition", emoji: "💊" },
      { value: "gain_muscle", label: "Gain Muscle", emoji: "💪" },
      { value: "explore", label: "Just Explore!", emoji: "🌍" },
    ],
  },
  {
    id: "preferred_regions",
    title: "Which Nigerian cuisines do you enjoy most?",
    emoji: "🗺️",
    multi: true,
    options: [
      { value: "yoruba", label: "Yoruba (Southwest)", emoji: "🟡" },
      { value: "igbo", label: "Igbo (Southeast)", emoji: "🟢" },
      { value: "hausa_fulani", label: "Hausa-Fulani (North)", emoji: "🔴" },
      { value: "efik_delta", label: "Efik/Delta (South-South)", emoji: "🔵" },
      { value: "middle_belt", label: "Middle Belt", emoji: "🟤" },
      { value: "diaspora_adapted", label: "Diaspora Fusion", emoji: "🌍" },
    ],
  },
  {
    id: "medical_conditions",
    title: "Any dietary conditions we should know about?",
    emoji: "⚕️",
    multi: true,
    options: [
      { value: "", label: "None", emoji: "✅" },
      { value: "diabetes", label: "Diabetes", emoji: "🩸" },
      { value: "hypertension", label: "Hypertension", emoji: "❤️" },
      { value: "high_cholesterol", label: "High Cholesterol", emoji: "🫀" },
      { value: "obesity", label: "Obesity", emoji: "⚖️" },
    ],
  },
  {
    id: "novelty_gradient",
    title: "How adventurous are you with food?",
    emoji: "🎲",
    options: [
      { value: "conservative", label: "I Love My Classics", emoji: "🏠" },
      { value: "balanced", label: "Mix of Both", emoji: "⚖️" },
      { value: "adventurous", label: "Surprise Me!", emoji: "🚀" },
    ],
  },
  {
    id: "spice_tolerance",
    title: "How much spice can you handle?",
    emoji: "🌶️",
    slider: true,
  },
];

export default function OnboardingPage() {
  const router = useRouter();
  const [step, setStep] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string | string[] | number>>({
    health_goal: "",
    preferred_regions: [],
    medical_conditions: [],
    novelty_gradient: "balanced",
    spice_tolerance: 0.5,
    daily_calorie_target: 2000,
  });
  const [loading, setLoading] = useState(false);

  const current = STEPS[step];

  const handleSelect = (value: string) => {
    if (current.multi) {
      const arr = (answers[current.id] as string[]) || [];
      if (value === "") {
        setAnswers({ ...answers, [current.id]: [] });
      } else if (arr.includes(value)) {
        setAnswers({ ...answers, [current.id]: arr.filter((v) => v !== value) });
      } else {
        setAnswers({ ...answers, [current.id]: [...arr.filter(v => v !== ""), value] });
      }
    } else {
      setAnswers({ ...answers, [current.id]: value });
    }
  };

  const handleNext = async () => {
    if (step < STEPS.length - 1) {
      setStep(step + 1);
      return;
    }
    setLoading(true);
    try {
      const token = getAuthToken();
      if (!token) { router.push("/login"); return; }
      await completeOnboarding(token, {
        health_goal: answers.health_goal as string,
        preferred_regions: answers.preferred_regions as string[],
        medical_conditions: (answers.medical_conditions as string[]).filter(Boolean),
        dietary_restrictions: [],
        novelty_gradient: answers.novelty_gradient as string,
        daily_calorie_target: answers.daily_calorie_target as number,
        spice_tolerance: answers.spice_tolerance as number,
      });
      router.push("/dashboard");
    } catch {
      router.push("/dashboard");
    }
    setLoading(false);
  };

  const isValid = current.multi
    ? true
    : current.slider
    ? true
    : !!(answers[current.id]);

  return (
    <div className={styles.page}>
      <div className={styles.glow} />
      <div className={styles.card}>
        <div className={styles.progress}>
          {STEPS.map((_, i) => (
            <div key={i} className={`${styles.dot} ${i <= step ? styles.dotActive : ""}`} />
          ))}
        </div>

        <div className={styles.stepContent}>
          <span className={styles.stepEmoji}>{current.emoji}</span>
          <h2 className={styles.stepTitle}>{current.title}</h2>

          {current.slider ? (
            <div className={styles.sliderWrap}>
              <div className={styles.sliderLabels}>
                <span>😌 Mild</span>
                <span>🌶️ Medium</span>
                <span>🔥 Max</span>
              </div>
              <input
                type="range"
                min={0}
                max={1}
                step={0.1}
                value={answers.spice_tolerance as number}
                onChange={(e) => setAnswers({ ...answers, spice_tolerance: parseFloat(e.target.value) })}
                className={styles.slider}
              />
            </div>
          ) : (
            <div className={styles.options}>
              {current.options?.map((opt) => {
                const selected = current.multi
                  ? (answers[current.id] as string[])?.includes(opt.value)
                  : answers[current.id] === opt.value;
                return (
                  <button
                    key={opt.value}
                    className={`${styles.option} ${selected ? styles.optionActive : ""}`}
                    onClick={() => handleSelect(opt.value)}
                  >
                    <span className={styles.optEmoji}>{opt.emoji}</span>
                    <span>{opt.label}</span>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        <div className={styles.actions}>
          {step > 0 && (
            <button className="btn btn-ghost" onClick={() => setStep(step - 1)}>
              ← Back
            </button>
          )}
          <button
            className="btn btn-primary btn-lg"
            onClick={handleNext}
            disabled={!isValid || loading}
            style={{ marginLeft: "auto" }}
          >
            {loading ? "Saving..." : step === STEPS.length - 1 ? "Finish →" : "Next →"}
          </button>
        </div>
      </div>
    </div>
  );
}
