interface VarietyRingProps {
  score: number;
  rank: string;
  size?: number;
}

const rankLabels: Record<string, string> = {
  creature_of_habit: "Creature of Habit",
  steady_eater: "Steady Eater",
  curious_cook: "Curious Cook",
  food_explorer: "Food Explorer",
  culinary_adventurer: "Culinary Adventurer",
};

function getScoreColor(score: number): string {
  if (score >= 80) return "#34D399";
  if (score >= 60) return "#2D6A4F";
  if (score >= 40) return "#FFB703";
  if (score >= 20) return "#F48C06";
  return "#EF4444";
}

export default function VarietyRing({ score, rank, size = 120 }: VarietyRingProps) {
  const radius = (size - 16) / 2;
  const circumference = 2 * Math.PI * radius;
  const progress = ((100 - score) / 100) * circumference;
  const color = getScoreColor(score);

  return (
    <div className="variety-ring" style={{ width: size, height: size }}>
      <svg width={size} height={size}>
        <circle
          className="variety-ring-bg"
          cx={size / 2}
          cy={size / 2}
          r={radius}
        />
        <circle
          className="variety-ring-progress"
          cx={size / 2}
          cy={size / 2}
          r={radius}
          stroke={color}
          strokeDasharray={circumference}
          strokeDashoffset={progress}
        />
      </svg>
      <div className="variety-ring-label">
        <div className="variety-ring-score" style={{ color }}>
          {score}
        </div>
        <div className="variety-ring-rank">
          {rankLabels[rank] || rank}
        </div>
      </div>
    </div>
  );
}
