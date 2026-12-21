import { CookbookBrowser } from "@/components/CookbookBrowser";
import { getCookbookManifest } from "@/lib/cookbookData";

export default function HomePage() {
  const manifest = getCookbookManifest();
  return <CookbookBrowser strategies={manifest.strategies} />;
}
