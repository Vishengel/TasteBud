/** Stand-in album art until the API sends cover images: two tones picked from the album or playlist name. */
const COVERS: [string, string][] = [
  ["#C9A46B", "#5B3A2A"],
  ["#E4E1D6", "#C2402E"],
  ["#E07A3F", "#F2D27A"],
  ["#2F5D8C", "#E9C46A"],
  ["#B7C9D6", "#5E7A8A"],
  ["#D98C9E", "#F3E1D6"],
  ["#2A1B3D", "#E5486B"],
  ["#8FC9AE", "#1F4A38"],
];

function hash(text: string): number {
  let h = 0;
  for (const char of text) h = (h * 31 + char.charCodeAt(0)) | 0;
  return Math.abs(h);
}

export const coverTones = (seed: string) => COVERS[hash(seed) % COVERS.length];

/** Friends keep the same badge colour everywhere. */
const FRIENDS: [string, string][] = [
  ["#F5A3B5", "#2A0F18"],
  ["#F2D27A", "#2B2108"],
  ["#8FC9AE", "#0E1F18"],
  ["#B7C9D6", "#0E1F18"],
  ["#E07A3F", "#2B1205"],
];
export const friendTones = (userId: string) => FRIENDS[hash(userId) % FRIENDS.length];
export const initials = (name: string) =>
  name
    .split(/[\s._-]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("") || "?";
