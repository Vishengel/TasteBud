import { setUserId } from "../lib/user";

/** Shows whose Spotify a page reads, with a way to switch account on a shared device. */
export function UserLine({ userId }: { userId: string }) {
  return (
    <span>
      As <span className="font-semibold text-text">{userId}</span>
      {" · "}
      <button type="button" onClick={() => setUserId("")} className="inline-flex min-h-11 items-center font-semibold text-accent underline-offset-2 hover:underline">
        Switch
      </button>
    </span>
  );
}
