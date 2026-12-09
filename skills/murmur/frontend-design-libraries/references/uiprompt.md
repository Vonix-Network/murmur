# uiprompt.art — UI Prompt Explorer / Gallery

## What it is
A gallery of AI-generation prompts targeted at producing complete UI themes. Each entry pairs a named visual theme (e.g. "Sketchbook Gallery", "Cyberpunk AI Editor") with a long natural-language prompt designed to be pasted into an LLM (Claude, Deepseek, etc.) to generate a working themed UI. A mix of free and Premium (gated) themes.

URL: https://uiprompt.art/ui-prompt-gallery

## How to use it
1. Browse the gallery, filter by **UI Style** or **Purpose**.
2. Click a theme card → modal opens → click **View Details** → land on `/theme/<slug>`.
3. On the theme page, read the **Suggested Prompt** section and use the **Copy prompt** button.
4. Optionally click **Online Preview** to see a live rendered example, and note the **Generated with** model + **Tech Stack** to reproduce.
5. Paste the prompt into your AI assistant of choice; pair with the listed stack (Tailwind, GSAP, Three.js, Paper.js, Shadcn UI, Chart.js, etc.).

Pagination is handled by a **Show More** button — roughly 6 themes per filter slice.

## MCP server
None. There is no MCP server, CLI, or API. Distribution is entirely human-driven via the web gallery. Contact: hi@uiprompt.art.

## Inventory

### By UI Style (32)
Skeuomorphic, Sketch, Material Design, Apple, Artistic, Gamified, Minimalist, Fluent Design, Cyberpunk, Ghibli Style, Biophilic, Brutalist, Glassmorphism, Neumorphism, Retro, Memphis, Dark Mode, Claymorphism, Swiss International, Organic, Atomic, Bauhaus, Vaporwave, Morphic UI, Aurora UI, Solarpunk, Mono-Design, Kawaii, Nordic, Steampunk.

### By Purpose (17)
Gallery, Dashboard, Productivity, Portfolio, E-Commerce, Blog, Gaming, Social, Landing-Page, AI Image Generator, Authentication, Mobile, News, Documentation, Entertainment, Community.

### Notable free themes seen
Sketchbook Gallery, Sketchy Dashboard, Creative Planner, Doodle Portfolio, Web3 Landingpage, Cyberpunk AI Editor, Eco Biophilic Hub, Glassmorphic AI News, Retro Computing, Clay AI Assistant.

### Premium-gated examples
Doodle Commerce, Artistic Blog.

## 3 representative prompts

### 1. Sketchbook Gallery — Skeuomorphic / Gallery (verbatim)
> Design an image gallery interface with a skeuomorphic sketchbook aesthetic featuring photo collections, artwork showcases, and image detail views that appear within a realistic artist's sketchbook or portfolio, inspired by Unsplash's clean gallery presentation but transformed with realistic paper textures. Use high-detail paper texture backgrounds with visible grain, slight discoloration, and occasional ruled lines, and a naturalistic color palette that emphasizes the artwork while using muted, paper-like tones (cream, soft gray, gentle tan) for the interface elements. Create engaging page-turn animations between gallery sections with realistic paper physics including page curl, slight transparency, and proper shadowing (similar to Flipboard's classic navigation but more detailed), while implementing zoom effects that mimic a magnifying glass or loupe tool. Design gallery thumbnails to appear as if they're attached to pages with corner mounts, washi tape, or paper clips, navigation elements that look like physical notebook tabs or bookmark ribbons (like Moleskine's physical notebook dividers), and filtering controls that resemble hand-labeled dividers. Include meta information for images as handwritten notes beside the artwork, captions that look like pencil annotations, and loading states visualized as sketches being drawn in real-time. Structure the gallery with intentional organization that mimics how an artist might arrange their physical portfolio, with clear visual pathways between related works and intuitive navigation between collections. The layout should maintain consistent margins like a real sketchbook with intentional alignment irregularities, creating an immersive browsing experience that balances artistic presentation with intuitive gallery navigation, making users feel like they're flipping through a treasured art collection rather than browsing a digital gallery.

Source: https://uiprompt.art/theme/sketchbook-gallery — Generated with Claude 3.7 Sonnet; stack: Tailwind CSS, PhotoSwipe, GSAP, Paper.js.

### 2. Cyberpunk AI Editor — Cyberpunk / AI Image Generator [structure-only]
Structure (typical of the gallery's prompts): opens with the high-level theme statement ("Design a cyberpunk-styled AI image generation interface…"), then specifies palette (neon magenta/cyan on near-black with scanline grain), typography (display monospace + glitch effects), layout (split-pane prompt vs. canvas with HUD overlays), motion (flicker, glitch transitions via GSAP/Three.js), and ends with experiential framing. Full text on /theme/cyberpunk-ai-editor.

### 3. Eco Biophilic Hub — Biophilic / Dashboard [structure-only]
Structure: prompt asks for a sustainability-oriented dashboard whose visual language draws on plant forms, natural textures, soft organic shapes, and earthy palette (moss, bark, soft sand), with subtle wind/leaf motion, hand-drawn iconography, and metric cards framed as terrariums or planters. Full text on /theme/eco-biophilic-hub.

> Each prompt follows a consistent rhetorical pattern: **(1) aesthetic premise → (2) palette + texture → (3) typography + iconography → (4) motion/interaction details → (5) information architecture → (6) experiential outcome.** That structure is portable to any new theme you author.

## Aesthetic notes
- Prompts are long-form prose (single paragraph or two), not XML-structured. They lean heavily on sensory and material metaphor ("paper grain", "page curl", "magnifying loupe") rather than design tokens.
- Each theme is opinionated and immersive — these are *expressive* themes, not neutral design systems.
- Tech stack is repeatedly Tailwind + an animation/canvas library (GSAP, Framer Motion, Three.js, Paper.js, Rough.js) + sometimes Shadcn UI / Chart.js for affordances.
- Generation model is most often **Claude 3.7 Sonnet**, occasionally **Deepseek V3**.

## License
Not stated on the gallery or theme pages. Premium tier gates a subset of themes (paywalled). Treat free prompts as inspiration-grade; check Terms of Service before commercial reuse.

## When to reach for uiprompt.art
- You want a **single bold themed UI** (cyberpunk dashboard, sketchbook portfolio, claymorphic AI assistant) and you want the prompt to do the heavy creative lifting.
- You need theme inspiration tied to a working live preview and a known tech stack.
- You are willing to do the design-token work yourself — these prompts describe a *vibe*, not a tokenized system.

## URLs
- Gallery: https://uiprompt.art/ui-prompt-gallery
- Theme page pattern: https://uiprompt.art/theme/<slug>
- Example: https://uiprompt.art/theme/sketchbook-gallery
- Premium: https://uiprompt.art (Premium Membership link in nav)
- Contact: hi@uiprompt.art
