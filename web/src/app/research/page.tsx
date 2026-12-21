import { ResearchLibrary } from "@/components/ResearchLibrary";
import { getCookbookManifest } from "@/lib/cookbookData";

export default function ResearchPage() {
  const manifest = getCookbookManifest();
  const papers = manifest.strategies.flatMap((s) =>
    s.papers.map((p) => ({
      ...p,
      strategyNumber: s.number,
      strategyTitle: s.title,
      strategySlug: s.slug,
      chapter: s.chapter,
    }))
  );

  return <ResearchLibrary papers={papers} />;
}
