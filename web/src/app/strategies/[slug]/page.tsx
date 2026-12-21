import { notFound } from "next/navigation";
import { RecipeDetailView } from "@/components/RecipeDetailView";
import { getAllSlugs, getCookbookManifest, getStrategyRecipe } from "@/lib/cookbookData";

export function generateStaticParams() {
  return getAllSlugs().map((slug) => ({ slug }));
}

export default async function StrategyPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const manifest = getCookbookManifest();
  const idx = manifest.strategies.findIndex((s) => s.slug === slug);
  if (idx === -1) notFound();

  const recipe = getStrategyRecipe(slug);
  const prevItem = idx > 0 ? manifest.strategies[idx - 1] : null;
  const nextItem = idx < manifest.strategies.length - 1 ? manifest.strategies[idx + 1] : null;

  return <RecipeDetailView recipe={recipe} prevItem={prevItem} nextItem={nextItem} />;
}
