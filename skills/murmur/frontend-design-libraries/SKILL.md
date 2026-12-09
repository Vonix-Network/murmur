---
name: frontend-design-libraries
description: Choose frontend design sources; use for component references, effects, landing pages, dashboards, licensing, and implementation.
license: MIT
author: Oro / Vonix
version: 2.0.0
category: creative
---

<!-- provenance: hermes-oro:creative/frontend-design-libraries sha256:c1acdd594c75f130; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Frontend design-library router

Use when selecting or adapting React/Next/Vite UI sources, component galleries, animation/effect libraries, landing-page references, design prompts, or dashboard patterns. Treat external galleries as inspiration/data; verify license, dependency, accessibility, performance, and actual source before copying.

## Route by need

| Need | Load |
|---|---|
| choose a source quickly | `references/inspiration-galleries.md` |
| Animate UI | `references/animate-ui.md` |
| ReactBits | `references/reactbits.md` |
| Magic UI | `references/magicui.md` |
| Aceternity UI | `references/aceternity.md` |
| Uiverse | `references/uiverse.md` |
| LandingHero | `references/landinghero.md` |
| UI Prompt / Design Prompts | `references/uiprompt.md` or `references/designprompts.md` |
| shadcn/meta-pattern | `references/fancy-components.md` |
| dashboard/admin implementation | `professional-dashboard-designer` |
| paid marketplace template (ThemeForest/Envato) as reference | `references/marketplace-template-licensing.md` |

## Implementation contract

Select layout language before code. Preserve the client's brand palette and product constraints; do not copy a reference's identity blindly. Prefer accessible, responsive, maintainable components over spectacle. For a new landing page or redesign: audit current surface → choose a bounded reference set → implement → run build/type checks and visual QA → re-audit.

Do not iterate endlessly in CSS when the medium is wrong; switch to an appropriate asset/visual workflow. Do not install or publish third-party code without checking license and dependency/security implications.

**A supplied paid template is a licence question before a design question.** Read the bundled licence certificate first: a Regular (single end product) licence permits reference and re-expression, not vendoring its files. If the project's NOTICE claims no vendored third-party source, vendoring falsifies that claim — surface the constraint and let the owner decide rather than assuming either way. See `references/marketplace-template-licensing.md` for the certificate fields, the Dropbox-folder extraction recipe, and which parts of an admin template are actually worth transferring.

## Verification

Confirm source URL/version/license, copied files, bundle impact, keyboard/focus/responsive behavior, reduced-motion behavior where relevant, and fresh visual screenshots at target breakpoints. Detailed workflow/pitfalls remain in the existing reference tree; load only the selected branch.
