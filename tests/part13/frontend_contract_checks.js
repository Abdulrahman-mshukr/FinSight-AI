// Dependency-free static checks for the deferred React/Vite source tree.
const fs = require("fs");
const path = require("path");
const root = path.resolve(__dirname, "../../frontend");
const required = [
  "package.json", "vite.config.ts", "tsconfig.json", "index.html",
  "src/main.tsx", "src/App.tsx", "src/api/client.ts",
  "src/pages/Dashboard.tsx", "src/pages/FinancialAnalytics.tsx",
  "src/pages/Valuation.tsx", "src/pages/Portfolio.tsx",
  "src/pages/RiskForecasting.tsx", "src/pages/FinancialResearch.tsx",
  "src/pages/Reports.tsx", "src/pages/Settings.tsx",
  "src/components/EmptyState.test.tsx"
];
const missing = required.filter((item) => !fs.existsSync(path.join(root, item)));
if (missing.length) {
  console.error("Missing frontend files:", missing.join(", "));
  process.exit(1);
}
const manifest = JSON.parse(fs.readFileSync(path.join(root, "package.json"), "utf8"));
const expected = {
  react: "19.3.1",
  "react-dom": "19.3.1",
  "react-router": "8.5.3",
  vite: "8.4.1",
  typescript: "7.0.2",
  vitest: "5.1.2"
};
for (const [name, version] of Object.entries(expected)) {
  const actual = manifest.dependencies?.[name] ?? manifest.devDependencies?.[name];
  if (actual !== version) {
    console.error(`Dependency manifest mismatch: ${name}: expected ${version}, got ${actual}`);
    process.exit(1);
  }
}
const app = fs.readFileSync(path.join(root, "src/App.tsx"), "utf8");
for (const route of ["/analytics", "/valuation", "/portfolio", "/risk", "/research", "/reports", "/settings"]) {
  if (!app.includes(`path="${route}"`)) {
    console.error("Missing frontend route:", route);
    process.exit(1);
  }
}
console.log(`Frontend static contract checks: PASS (${required.length} required files, ${Object.keys(expected).length} pinned dependencies, 7 routes)`);
