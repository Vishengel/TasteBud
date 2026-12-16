import { coverTones, friendTones, initials } from "../lib/colour";

/** Album or playlist art. Until the API sends images it is a two-tone tile made from the name. */
export function Cover({ seed, size = 48, badge }: { seed: string; size?: number; badge?: { userId: string; label?: string } }) {
  const [base, accent] = coverTones(seed);
  return (
    <span className="relative shrink-0" style={{ width: size, height: size }}>
      <span aria-hidden="true" className="absolute inset-0 overflow-hidden rounded-cover" style={{ background: base }}>
        <span className="absolute rounded-full"
          style={{ background: accent, width: size * 0.7, height: size * 0.7, left: size * 0.38, top: size * 0.38 }} />
      </span>
      {badge && <Badge userId={badge.userId} label={badge.label} />}
    </span>
  );
}

function Badge({ userId, label }: { userId: string; label?: string }) {
  const [background, color] = friendTones(userId);
  return (
    <span role="img" aria-label={`Added by ${label ?? userId}`}
      className="absolute -right-1.5 -bottom-1.5 flex size-[22px] items-center justify-center rounded-full border-2 border-ground text-[10px] font-bold"
      style={{ background, color }}>
      {initials(label ?? userId)}
    </span>
  );
}
