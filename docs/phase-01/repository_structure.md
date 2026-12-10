# Proposed Git Repository Structure

```text
FinSight-AI/
├── README.md
├── LICENSE                         # قرار قانوني مستقل قبل إضافته
├── pyproject.toml
├── .env.example
├── .gitignore
├── .gitattributes
├── docs/
│   ├── phase-01/                   # هذه الحزمة التخطيطية
│   ├── architecture/
│   ├── data-governance/
│   ├── formulas/
│   └── operations/
├── src/
│   └── finsight/
│       ├── api/
│       ├── application/
│       ├── domain/
│       │   ├── financial_statements/
│       │   ├── ratios/
│       │   ├── valuation/
│       │   ├── portfolio/
│       │   └── risk/
│       ├── data/
│       │   ├── connectors/
│       │   ├── ingestion/
│       │   ├── normalization/
│       │   └── quality/
│       ├── rag/
│       │   ├── parsing/
│       │   ├── chunking/
│       │   ├── embeddings/
│       │   ├── retrieval/
│       │   └── citations/
│       ├── agents/
│       │   ├── orchestrator/
│       │   ├── research/
│       │   ├── financial_analysis/
│       │   ├── valuation/
│       │   ├── portfolio/
│       │   ├── risk/
│       │   ├── forecasting/
│       │   └── reporting/
│       ├── ai/
│       │   ├── providers/
│       │   ├── prompts/
│       │   └── schemas/
│       ├── evaluation/
│       ├── llmops/
│       ├── reporting/
│       └── infrastructure/
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   ├── features/
│   │   ├── charts/
│   │   ├── i18n/
│   │   └── styles/
│   └── package.json
├── migrations/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── financial/
│   ├── rag/
│   ├── agents/
│   ├── evaluation/
│   └── api/
├── datasets/
│   ├── evaluation/                 # بيانات مصطنعة/مرخصة فقط
│   └── fixtures/
├── scripts/
├── data/                            # local only; excluded from Git
│   ├── raw/
│   ├── staging/
│   ├── processed/
│   ├── documents/
│   ├── exports/
│   └── quarantine/
└── reports/                          # excluded if it contains user data
```

## قواعد الهيكل

- لا تنشئ جميع الملفات فارغة عند البداية؛ تُنشأ عند وصول المرحلة.
- استخدم أسماء الملفات والمجلدات البرمجية بالإنجليزية.
- `data/`, `.env`, model weights, private PDFs, portfolio files, logs containing personal data and database dumps must be excluded from Git.
- وثائق Phase 01 هي أول ملفات التصميم. لا يُنشأ `src/` أو `frontend/` قبل الجزء الذي يقتضي ذلك.
- يمكن إعادة تسمية الهيكل فقط عبر ADR موثق، لتجنب تغيير المسارات المتكرر.
