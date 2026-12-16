type Props = { title: string; description: string };

/** Stand-in until the page itself moves over from NiceGUI (ticket 119). */
export function PlaceholderPage({ title, description }: Props) {
  return (
    <>
      <header className="rounded-b-sheet bg-sleeve px-5 pt-14 pb-6">
        <h1 className="m-0 text-title font-[750]">{title}</h1>
        <p className="mt-2 mb-0 text-secondary text-text-muted">{description}</p>
      </header>
      <p className="px-5 pt-6 text-body text-text-muted">This page moves over from the old app in the next step.</p>
    </>
  );
}
