import { MatrixTable } from "@/components/MatrixTable";
import { getCookbookManifest } from "@/lib/cookbookData";

export default function MatrixPage() {
  const manifest = getCookbookManifest();
  return <MatrixTable strategies={manifest.strategies} />;
}
