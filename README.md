# FinSight AI

<div dir="ltr" align="left">

### Financial Intelligence · Analytics · Forecasting · Investment Research

**From Financial Data to Clearer, Evidence-Led Decisions.**

**PRIVATE REPOSITORY** &nbsp; · &nbsp; **PROPRIETARY** &nbsp; · &nbsp; **EN-GB / AR-SA** &nbsp; · &nbsp; **ACTIVE DEVELOPMENT**

</div>

---

## Contents

- [Project Overview](#project-overview)
- [Product Focus](#product-focus)
- [Core Workspace](#core-workspace)
- [Technology Overview](#technology-overview)
- [High-Level Architecture](#high-level-architecture)
- [Interface and Accessibility](#interface-and-accessibility)
- [Engineering Quality](#engineering-quality)
- [Security and Data Protection](#security-and-data-protection)
- [Repository Organisation](#repository-organisation)
- [Project Status](#project-status)
- [Licence and Ownership](#licence-and-ownership)
- [Financial Disclaimer](#financial-disclaimer)
- [نبذة عن المشروع](#نبذة-عن-المشروع)
- [مجالات المنصة](#مجالات-المنصة)
- [التقنيات والمعمارية](#التقنيات-والمعمارية)
- [الواجهة وتجربة الاستخدام](#الواجهة-وتجربة-الاستخدام)
- [الأمن وحماية البيانات](#الأمن-وحماية-البيانات)
- [الملكية والترخيص](#الملكية-والترخيص)
- [إخلاء المسؤولية المالية](#إخلاء-المسؤولية-المالية)

---

## Project Overview

**FinSight AI** is a proprietary financial intelligence and analytics platform designed to bring financial information, market context, portfolio-oriented analysis, risk monitoring and reporting into a coherent analytical workspace.

The project combines a structured application experience with a data-oriented engineering foundation. Its purpose is to help organise complex financial information, make analytical workflows easier to navigate, and present relevant indicators through clear, consistent and accessible interfaces.

FinSight AI is developed as a substantial software engineering and portfolio project. Its implementation is actively refined through planned development phases, controlled changes, documented verification and quality checks.

> **Project classification:** Proprietary software. Private repository. All rights reserved. This repository is not an open-source project and does not grant public reuse rights.

## Product Focus

FinSight AI brings together several related areas of financial analysis and software engineering:

| Area | Project focus |
|---|---|
| Financial intelligence | Organised presentation of financial information and analytical context. |
| Market analysis | Market-oriented views and tools for reviewing relevant information. |
| Portfolio analysis | Portfolio-focused analytical workflows and indicators. |
| Risk management | Risk monitoring, risk-factor presentation and interactive risk visualisation. |
| Reporting | Report-oriented workflows, including a configurable report-building interface. |
| AI-assisted analysis | Dedicated interface areas for AI-related insights, subject to the capabilities enabled in the relevant project build. |
| Data engineering | Structured application and data-layer foundations for reliable analytical workflows. |

The exact availability of individual capabilities depends on the current project build and its configured services and data sources.

## Core Workspace

The application includes a set of integrated work areas, including:

- **Dashboard** — a consolidated view of key indicators and selected analytical information.
- **Markets** — market-oriented views for reviewing financial context and movements.
- **Risk Management** — risk-focused analysis, including an interactive risk map and risk-factor presentation.
- **Reports** — report workflows and a report-builder interface.
- **AI Insights** — a dedicated workspace for AI-related analytical insights.
- **Global Search** — an application-wide search interaction.
- **Workspace Preferences** — interface and user-experience settings, including appearance and language preferences.

The interface is designed to keep navigation, analytical content and controls visually consistent across the workspace.

## Technology Overview

The project uses a modern application stack. The following technologies are part of the current engineering environment; exact dependency versions are maintained in the repository's dependency and lock files.

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript and Vite |
| Backend API | Python and FastAPI |
| Data access and migrations | SQLAlchemy and Alembic |
| Database | PostgreSQL |
| Vector data capability | pgvector |
| Database connectivity | Psycopg |
| Local infrastructure | Docker Desktop and Docker Compose |
| Frontend quality checks | TypeScript, Vitest and Vite production build |

Third-party technologies remain subject to their respective licences and notices. Their inclusion in this table does not transfer ownership of those technologies to the project author.

## High-Level Architecture

The following diagram presents a high-level conceptual view of the application. It is intentionally not a deployment diagram and does not disclose secrets, network topology or environment-specific infrastructure details.

```mermaid
flowchart TB
    U[User]
    FE[FinSight AI Web Interface<br/>React · TypeScript · Vite]
    API[Application API<br/>Python · FastAPI]
    SVC[Application and Analytics Services]
    DB[(PostgreSQL<br/>with pgvector)]

    U --> FE
    FE <--> API
    API --> SVC
    SVC <--> DB
```

The implementation details, service boundaries and data flows are maintained in the private project documentation and source tree. This overview should not be treated as a complete technical specification.

## Interface and Accessibility

FinSight AI has a bilingual interface strategy with distinct layout-direction requirements:

- **British English (`en-GB`)** — left-to-right layout and reading order.
- **Formal Arabic (`ar-SA`)** — right-to-left layout and reading order.
- Consistent language switching and direction-aware interface behaviour.
- Separate dark and light appearance modes, with the light experience following the **NEXUS LIGHT** visual direction.
- Consistent interface hierarchy, spacing, controls and visual feedback across the main workspace.
- Responsive layout considerations and attention to keyboard focus and reduced-motion preferences.

The project aims to present financial information with a restrained, technical visual language: clear hierarchy, disciplined colour use and readable data presentation.

## Engineering Quality

Development is organised into controlled implementation phases. Changes are assessed against the relevant baseline and verified using project-local checks where applicable.

Frontend verification performed during the current development cycle has included:

- TypeScript static checking.
- Vitest test execution.
- Vite production builds.
- Targeted regression checks for interface behaviour and localisation.
- Source-integrity checks and review of affected files.

A successful build or automated test run does not, by itself, establish that every workflow is production-ready. Functional, visual, security and data-quality reviews remain part of the project acceptance process.

## Security and Data Protection

The private repository may contain implementation details that should not be exposed publicly. Repository preparation and maintenance must therefore account for:

- Environment files, credentials, API keys, access tokens and certificates.
- Local databases, database volumes, backups and database exports.
- User-provided, confidential, personal or otherwise restricted financial information.
- Model files, private datasets, logs and generated artefacts that have not been approved for publication.
- Local development environments, dependency caches and build outputs that do not belong in source control.

Secrets must be supplied through appropriately protected local configuration and must never be committed to version control. Example configuration files must contain placeholders only.

## Repository Organisation

The repository is organised around the application, supporting infrastructure, dependency declarations and project documentation. The principal areas include:

| Path | Purpose |
|---|---|
| `backend/` | Backend application and API implementation. |
| `frontend/` | Web application, interface components and frontend assets. |
| `infrastructure/` | Local infrastructure and supporting service configuration. |
| `docs/` | Project documentation, architecture material and implementation records. |
| `requirements/` | Python dependency declarations organised by project requirements. |

The repository may contain additional directories for tests, scripts, data contracts and supporting engineering resources. The actual checked-in tree is authoritative.

## Project Status

**Status: Active development.**

FinSight AI is maintained through controlled development phases. Features, interfaces, architecture and documentation may evolve as each phase is implemented, tested and reviewed.

A feature should be considered complete only when its implementation, integration and relevant verification have been reviewed and accepted. This README is an overview, not a guarantee of production suitability or service availability.

## Licence and Ownership

The project is proprietary and **All Rights Reserved**. The full project licence is maintained as a separate file in the repository root:

**[View the `LICENSE` file](LICENSE)**

The proprietary licence applies only to original materials that the rights holder owns or is legally authorised to license. Third-party and open-source components remain governed by their own applicable licences. Public visibility of this README or a project showcase does not grant a licence to the private source code.

Third-party notices and component-level licence obligations must be reviewed separately before distribution or publication.

## Financial Disclaimer

FinSight AI is a software and analytical project. It is provided for informational, educational, research and technical evaluation purposes. It does not constitute personal financial advice, investment advice, a recommendation to buy or sell a financial instrument, or a guarantee of investment performance.

Financial data, calculations, assumptions, model outputs and analytical results may contain errors, limitations or delays. They should be independently checked against authoritative sources before being relied upon. Investment decisions remain the responsibility of the relevant decision-maker.

---

## <span dir="rtl">نبذة عن المشروع</span>

<p dir="rtl" align="right"><strong>FinSight AI</strong> منصة خاصة للاستخبارات والتحليلات المالية، تهدف إلى جمع المعلومات المالية والسياق المرتبط بالأسواق وتحليلات المحافظ ومراقبة المخاطر وإعداد التقارير ضمن مساحة عمل تحليلية موحّدة.</p>

<p dir="rtl" align="right">يجمع المشروع بين تجربة تطبيقية منظمة وبنية هندسية موجّهة للبيانات. ويتمثل هدفه في تنظيم المعلومات المالية المعقدة، وتيسير الوصول إلى مسارات التحليل، وعرض المؤشرات ذات الصلة من خلال واجهات واضحة ومتسقة وقابلة للاستخدام.</p>

<p dir="rtl" align="right">يُطوَّر FinSight AI بوصفه مشروعاً هندسياً وبرمجياً متكاملاً وعملاً ضمن ملف الأعمال المهنية، ويخضع لمراحل تطوير مخططة وتغييرات منضبطة وعمليات تحقق موثقة وفحوصات جودة.</p>

<p dir="rtl" align="right"><strong>تصنيف المشروع:</strong> برنامج مملوك ملكية خاصة، ومستودعه خاص، وجميع الحقوق محفوظة. ولا يُعد المشروع مفتوح المصدر، ولا يمنح الجمهور حقوقاً عامة في إعادة استخدامه.</p>

## <span dir="rtl">مجالات المنصة</span>

<table dir="rtl" align="right">
<thead><tr><th dir="rtl" align="right">المجال</th><th dir="rtl" align="right">نطاق العمل</th></tr></thead>
<tbody>
<tr><td dir="rtl" align="right">الاستخبارات المالية</td><td dir="rtl" align="right">تنظيم المعلومات المالية وعرضها ضمن سياق تحليلي واضح.</td></tr>
<tr><td dir="rtl" align="right">تحليل الأسواق</td><td dir="rtl" align="right">واجهات وأدوات لمراجعة المعلومات المرتبطة بالأسواق والتغيرات ذات الصلة.</td></tr>
<tr><td dir="rtl" align="right">تحليل المحافظ</td><td dir="rtl" align="right">مسارات عمل ومؤشرات تحليلية مرتبطة بالمحافظ الاستثمارية.</td></tr>
<tr><td dir="rtl" align="right">إدارة المخاطر</td><td dir="rtl" align="right">متابعة المخاطر وعرض عواملها وتمثيلها بصرياً من خلال خريطة تفاعلية.</td></tr>
<tr><td dir="rtl" align="right">التقارير</td><td dir="rtl" align="right">مسارات إعداد التقارير، بما في ذلك واجهة لبناء التقارير وتخصيصها.</td></tr>
<tr><td dir="rtl" align="right">التحليل المدعوم بالذكاء الاصطناعي</td><td dir="rtl" align="right">مساحات مخصصة للرؤى التحليلية المرتبطة بالذكاء الاصطناعي، وفق الإمكانات المفعّلة في إصدار المشروع المعني.</td></tr>
<tr><td dir="rtl" align="right">هندسة البيانات</td><td dir="rtl" align="right">أسس منظمة للتطبيق وطبقة البيانات لدعم مسارات التحليل.</td></tr>
</tbody></table>

<p dir="rtl" align="right">يتوقف توافر كل وظيفة على إصدار المشروع الحالي والخدمات ومصادر البيانات التي جرى إعدادها لذلك الإصدار.</p>

## <span dir="rtl">مساحات العمل الرئيسية</span>

<ul dir="rtl" align="right">
<li><strong>لوحة المعلومات:</strong> عرض موحّد للمؤشرات الرئيسية ومجموعة مختارة من المعلومات التحليلية.</li>
<li><strong>الأسواق:</strong> واجهات لمراجعة السياق السوقي والتحركات المالية.</li>
<li><strong>إدارة المخاطر:</strong> مساحة للتحليل المرتبط بالمخاطر، بما في ذلك خريطة تفاعلية وعرض عوامل المخاطر.</li>
<li><strong>التقارير:</strong> مسارات إعداد التقارير وواجهة بناء التقارير.</li>
<li><strong>الرؤى المدعومة بالذكاء الاصطناعي:</strong> مساحة مخصصة للرؤى والتحليلات المرتبطة بالذكاء الاصطناعي.</li>
<li><strong>البحث الشامل:</strong> آلية بحث على مستوى التطبيق.</li>
<li><strong>تفضيلات مساحة العمل:</strong> إعدادات الواجهة وتجربة الاستخدام، بما في ذلك المظهر واللغة.</li>
</ul>

<p dir="rtl" align="right">صُممت الواجهة للمحافظة على الاتساق البصري والتنظيمي بين التنقل والمحتوى التحليلي وأدوات التحكم في مختلف أجزاء مساحة العمل.</p>

## <span dir="rtl">التقنيات والمعمارية</span>

<p dir="rtl" align="right">يعتمد المشروع على مجموعة حديثة من تقنيات تطوير التطبيقات. والتقنيات الواردة أدناه جزء من البيئة الهندسية الحالية، بينما تُحفظ الإصدارات الدقيقة للاعتماديات في ملفات المتطلبات وملفات القفل داخل المستودع.</p>

<table dir="rtl" align="right">
<thead><tr><th dir="rtl" align="right">الطبقة</th><th dir="rtl" align="right">التقنيات</th></tr></thead>
<tbody>
<tr><td dir="rtl" align="right">الواجهة الأمامية</td><td dir="ltr" align="left">React · TypeScript · Vite</td></tr>
<tr><td dir="rtl" align="right">واجهة الخادم البرمجية</td><td dir="ltr" align="left">Python · FastAPI</td></tr>
<tr><td dir="rtl" align="right">الوصول إلى البيانات والترحيلات</td><td dir="ltr" align="left">SQLAlchemy · Alembic</td></tr>
<tr><td dir="rtl" align="right">قاعدة البيانات</td><td dir="ltr" align="left">PostgreSQL</td></tr>
<tr><td dir="rtl" align="right">دعم البيانات المتجهية</td><td dir="ltr" align="left">pgvector</td></tr>
<tr><td dir="rtl" align="right">الاتصال بقاعدة البيانات</td><td dir="ltr" align="left">Psycopg</td></tr>
<tr><td dir="rtl" align="right">البنية المحلية</td><td dir="ltr" align="left">Docker Desktop · Docker Compose</td></tr>
<tr><td dir="rtl" align="right">فحوصات جودة الواجهة الأمامية</td><td dir="ltr" align="left">TypeScript · Vitest · Vite production build</td></tr>
</tbody></table>

<p dir="rtl" align="right">تظل التقنيات والمكونات التابعة لأطراف ثالثة خاضعة لتراخيصها وإشعاراتها الخاصة. ولا يؤدي إدراجها هنا إلى نقل ملكيتها إلى صاحب المشروع.</p>

### <span dir="rtl">التصور المعماري عالي المستوى</span>

<p dir="rtl" align="right">يوضح المخطط السابق تصوراً عاماً للعلاقة بين واجهة المستخدم وواجهة التطبيق وخدمات التحليل وطبقة البيانات. ولا يُعد مخطط نشر تفصيلياً، ولا يكشف طوبولوجيا الشبكة أو تفاصيل البنية التحتية الخاصة أو الأسرار التشغيلية.</p>

<p dir="rtl" align="right">تُحفظ التفاصيل التنفيذية وحدود الخدمات وتدفقات البيانات ضمن وثائق المشروع الخاصة وشيفرته المصدرية. ولا ينبغي اعتبار هذا العرض بديلاً عن المواصفات التقنية الكاملة.</p>

## <span dir="rtl">الواجهة وتجربة الاستخدام</span>

<p dir="rtl" align="right">يعتمد FinSight AI واجهة ثنائية اللغة مع متطلبات مستقلة لاتجاه التخطيط والقراءة:</p>

<ul dir="rtl" align="right">
<li><strong>الإنجليزية البريطانية (<span dir="ltr">en-GB</span>):</strong> تخطيط واتجاه قراءة من اليسار إلى اليمين.</li>
<li><strong>العربية الفصحى الرسمية (<span dir="ltr">ar-SA</span>):</strong> تخطيط واتجاه قراءة من اليمين إلى اليسار.</li>
<li>التبديل المنظم بين اللغتين مع مراعاة اتجاه الواجهة.</li>
<li>نمطا المظهر الداكن والفاتح، مع اعتماد التوجه البصري <span dir="ltr">NEXUS LIGHT</span> للتجربة الفاتحة.</li>
<li>اتساق التسلسل البصري والمسافات وعناصر التحكم والاستجابات المرئية في مساحة العمل الرئيسية.</li>
<li>مراعاة تخطيطات الشاشات المختلفة، ومؤشرات التركيز بلوحة المفاتيح، وتفضيلات تقليل الحركة.</li>
</ul>

<p dir="rtl" align="right">يستهدف المشروع تقديم المعلومات المالية بلغة بصرية تقنية ومنضبطة، تقوم على وضوح التسلسل الهرمي، والاعتدال في استخدام الألوان، وسهولة قراءة البيانات.</p>

## <span dir="rtl">الجودة الهندسية والتحقق</span>

<p dir="rtl" align="right">تُنظم أعمال التطوير ضمن مراحل تنفيذية منضبطة. وتُراجع التغييرات بالرجوع إلى الحالة المرجعية ذات الصلة، وتُنفذ فحوصات محلية بحسب نطاق التغيير.</p>

<p dir="rtl" align="right">وشملت عمليات التحقق المنفذة خلال دورة التطوير الحالية للواجهة الأمامية ما يأتي:</p>

<ul dir="rtl" align="right">
<li>الفحص الساكن لشيفرة <span dir="ltr">TypeScript</span>.</li>
<li>تنفيذ اختبارات <span dir="ltr">Vitest</span>.</li>
<li>إنشاء بناء إنتاجي باستخدام <span dir="ltr">Vite</span>.</li>
<li>فحوصات ارتدادية محددة لسلوك الواجهة والتوطين اللغوي.</li>
<li>التحقق من سلامة الملفات ومراجعة الملفات المتأثرة بالتغيير.</li>
</ul>

<p dir="rtl" align="right">لا يثبت نجاح البناء أو الاختبارات الآلية، بمفرده، أن جميع مسارات العمل جاهزة للاستخدام الإنتاجي. وتظل المراجعات الوظيفية والبصرية والأمنية ومراجعات جودة البيانات جزءاً من عملية قبول المشروع.</p>

## <span dir="rtl">الأمن وحماية البيانات</span>

<p dir="rtl" align="right">قد يحتوي المستودع الخاص على تفاصيل تنفيذية لا ينبغي إتاحتها للعامة. ولذلك يجب أن تراعي تهيئة المستودع وصيانته ما يأتي:</p>

<ul dir="rtl" align="right">
<li>ملفات البيئة وبيانات الاعتماد ومفاتيح <span dir="ltr">API</span> ورموز الوصول والشهادات.</li>
<li>قواعد البيانات المحلية وأحجام تخزينها ونسخها الاحتياطية وملفات تصديرها.</li>
<li>بيانات المستخدمين أو البيانات المالية السرية أو الشخصية أو المقيدة بأي صورة أخرى.</li>
<li>ملفات النماذج ومجموعات البيانات الخاصة والسجلات والملفات الناتجة التي لم يُصرح بنشرها.</li>
<li>بيئات التطوير المحلية وذاكرات الاعتماديات المؤقتة وملفات البناء التي لا تدخل ضمن المصدر البرمجي.</li>
</ul>

<p dir="rtl" align="right">يجب تمرير الأسرار من خلال إعدادات محلية محمية على النحو المناسب، ويحظر إيداعها في نظام التحكم بالإصدارات. كما يجب ألا تتضمن ملفات الإعدادات النموذجية إلا قيماً توضيحية غير حقيقية.</p>

## <span dir="rtl">تنظيم المستودع</span>

<p dir="rtl" align="right">ينظم المستودع حول التطبيق والبنية التحتية المساندة وتعريفات الاعتماديات ووثائق المشروع. وتشمل المجلدات الرئيسية ما يأتي:</p>

<table dir="rtl" align="right">
<thead><tr><th dir="rtl" align="right">المسار</th><th dir="rtl" align="right">الغرض</th></tr></thead>
<tbody>
<tr><td dir="ltr" align="left"><code>backend/</code></td><td dir="rtl" align="right">تنفيذ الخادم والواجهة البرمجية للتطبيق.</td></tr>
<tr><td dir="ltr" align="left"><code>frontend/</code></td><td dir="rtl" align="right">تطبيق الويب ومكونات الواجهة وأصولها.</td></tr>
<tr><td dir="ltr" align="left"><code>infrastructure/</code></td><td dir="rtl" align="right">إعدادات البنية التحتية المحلية والخدمات المساندة.</td></tr>
<tr><td dir="ltr" align="left"><code>docs/</code></td><td dir="rtl" align="right">وثائق المشروع ومواد المعمارية وسجلات التنفيذ.</td></tr>
<tr><td dir="ltr" align="left"><code>requirements/</code></td><td dir="rtl" align="right">تعريفات اعتماديات Python المنظمة وفق متطلبات المشروع.</td></tr>
</tbody></table>

<p dir="rtl" align="right">قد يتضمن المستودع مجلدات إضافية للاختبارات والنصوص البرمجية وعقود البيانات والموارد الهندسية المساندة. ويظل هيكل الملفات الفعلي المودع في المستودع هو المرجع المعتمد.</p>

## <span dir="rtl">حالة المشروع</span>

<p dir="rtl" align="right"><strong>الحالة: قيد التطوير النشط.</strong></p>

<p dir="rtl" align="right">تتم صيانة FinSight AI من خلال مراحل تطوير منضبطة. وقد تتطور الوظائف والواجهات والمعمارية والوثائق مع تنفيذ كل مرحلة واختبارها ومراجعتها.</p>

<p dir="rtl" align="right">ولا تُعد أي وظيفة مكتملة إلا بعد مراجعة تنفيذها وربطها والتحقق من متطلباتها وقبولها. وتمثل هذه الوثيقة عرضاً عاماً للمشروع، ولا تشكل ضماناً لجاهزيته الإنتاجية أو لاستمرار توافر أي خدمة.</p>

## <span dir="rtl">الملكية والترخيص</span>

<p dir="rtl" align="right">المشروع برنامج مملوك ملكية خاصة، وجميع الحقوق محفوظة. ويُحفظ الترخيص الكامل للمشروع في ملف مستقل ضمن جذر المستودع:</p>

<p dir="rtl" align="right"><strong><a href="LICENSE">الاطلاع على ملف الترخيص المستقل <code>LICENSE</code></a></strong></p>

<p dir="rtl" align="right">يقتصر الترخيص الخاص على المواد الأصلية التي يملك صاحب الحق صلاحية الترخيص بها نظاماً. وتظل مكونات الأطراف الثالثة والبرمجيات مفتوحة المصدر خاضعة لتراخيصها المنطبقة. ولا تمنح إتاحة ملف README أو عرض المشروع للعامة أي ترخيص للوصول إلى الشيفرة المصدرية الخاصة.</p>

<p dir="rtl" align="right">ويجب مراجعة إشعارات الأطراف الثالثة والتزامات تراخيص المكونات بصورة مستقلة قبل أي توزيع أو نشر.</p>

## <span dir="rtl">إخلاء المسؤولية المالية</span>

<p dir="rtl" align="right">FinSight AI مشروع برمجي وتحليلي، وتُتاح مواده لأغراض المعلومات والتعلم والبحث والتقييم التقني. ولا يشكل المشروع مشورة مالية شخصية أو مشورة استثمارية أو توصية بشراء أداة مالية أو بيعها، ولا يقدم ضماناً بتحقيق عائد استثماري.</p>

<p dir="rtl" align="right">قد تتضمن البيانات المالية والحسابات والافتراضات ومخرجات النماذج والنتائج التحليلية أخطاءً أو قيوداً أو تأخراً في التحديث. وينبغي التحقق منها بصورة مستقلة بالرجوع إلى مصادر موثوقة قبل الاعتماد عليها. وتظل القرارات الاستثمارية مسؤولية متخذ القرار المعني.</p>

---

<div align="center" dir="ltr">

**FinSight AI**  
*Financial Intelligence · Analytics · Forecasting · Investment Research*

Copyright © 2026 Abdulrahman M. Shukr. All rights reserved.

</div>
