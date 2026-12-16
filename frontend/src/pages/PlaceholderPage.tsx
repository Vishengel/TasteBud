import { Header } from "../components/Header";

type Props = { title: string; description: string };

export function PlaceholderPage({ title, description }: Props) {
  return <Header title={title} subtitle={description} />;
}
