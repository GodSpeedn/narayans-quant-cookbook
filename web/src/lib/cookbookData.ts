import fs from "node:fs";
import path from "node:path";
import type { CookbookManifest, StrategyRecipe } from "@/types/cookbook";

const GENERATED_DIR = path.join(process.cwd(), "src", "data", "generated");

export function getCookbookManifest(): CookbookManifest {
  const filePath = path.join(GENERATED_DIR, "cookbook_index.json");
  const raw = fs.readFileSync(filePath, "utf-8");
  return JSON.parse(raw) as CookbookManifest;
}

export function getStrategyRecipe(slug: string): StrategyRecipe {
  const filePath = path.join(GENERATED_DIR, "recipes", `${slug}.json`);
  const raw = fs.readFileSync(filePath, "utf-8");
  return JSON.parse(raw) as StrategyRecipe;
}

export function getAllSlugs(): string[] {
  const manifest = getCookbookManifest();
  return manifest.strategies.map((s) => s.slug);
}
