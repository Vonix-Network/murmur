# ReactBits

## What it is
ReactBits (https://reactbits.dev) is an open-source library of animated, interactive, and customizable React components aimed at creative developers. It is built and maintained by **David Haz** (`DavidHDev` on GitHub). Rather than generic application primitives, it focuses on animated text, WebGL/shader backgrounds, scroll/cursor effects, and decorative UI components for distinctive landing pages and marketing surfaces. The current official README states **165+ free components**, minimal dependencies, four variants per component, and copy-paste readiness; treat counts and catalog membership as source-versioned facts rather than permanent guarantees.

## Tech stack
- **React**: modern React (function components + hooks). Components ship in **4 flavors per component**: JS+CSS, JS+Tailwind, TS+CSS, TS+Tailwind.
- **TypeScript**: yes — first-class, dedicated TS variants for every component.
- **Styling**: plain CSS OR TailwindCSS — your choice per-component variant.
- **Animation libraries** (per-component, not a single global dep):
  - `gsap` + `@gsap/react` (text animations like SplitText use GSAP + ScrollTrigger + SplitText plugin) — verified from `SplitText-TS-TW.json` registry: `"dependencies": ["gsap@^3.13.0", "@gsap/react@^2.1.2"]`.
  - `motion` (Framer Motion's successor package `motion@^12.x`) — verified from `Dock-TS-TW.json`: `"dependencies": ["motion@^12.23.12"]`.
  - `ogl` (lightweight WebGL library) for shader backgrounds — verified from `Aurora-TS-TW.json`: `"dependencies": ["ogl@^1.0.11"]`.
  - Other components additionally pull in `three` / `@react-three/fiber`, `matter-js`, etc. (unverified per-component but referenced in repo).
- **Delivery**: a shadcn-compatible registry at `https://reactbits.dev/r/{Name}-{JS|TS}-{CSS|TW}.json` returning JSON in the `registry-item` schema (`$schema: https://ui.shadcn.com/schema/registry-item.json`).

## Install / setup
ReactBits’ official installation source supports **manual copy/paste** plus two registry CLIs: **shadcn** and **jsrepo**. Choose the component variant first; the suffix is `JS-CSS`, `JS-TW`, `TS-CSS`, or `TS-TW`.

**Manual (copy/paste)** — select the preferred language/style variant, install the dependencies listed by that component’s registry item, copy the source, and adapt its props/styles to the target project. Dependencies are component-specific; for example, the current `SplitText-TS-TW` registry item lists `gsap@^3.13.0` and `@gsap/react@^2.1.2`, while `BlurText-TS-TW` lists `motion@^12.23.12`.

**shadcn registry:**
```bash
npx shadcn@latest add @react-bits/<ComponentName>-<JS|TS>-<CSS|TW>
npx shadcn@latest add @react-bits/BlurText-TS-TW
```

**jsrepo registry:**
```bash
npx jsrepo@latest add https://reactbits.dev/r/<ComponentName>-<JS|TS>-<CSS|TW>
npx jsrepo@latest add https://reactbits.dev/r/SplitText-TS-TW
```

The official installation source states that both registries fetch the same source. If the project uses another package runner, replace the `npx` prefix as documented: `pnpm dlx`, `yarn`, or `bun x --bun`.

For the shadcn MCP registry to resolve `@react-bits`, add this to the project’s `components.json`:
```json
{
  "registries": {
    "@react-bits": "https://reactbits.dev/r/{name}.json"
  }
}
```

The component registry is directly inspectable at `https://reactbits.dev/r/{Name}-{JS|TS}-{CSS|TW}.json`. Read its `dependencies`, `registryDependencies`, `files`, and `$schema` before installing; do not infer dependencies from a component name or a neighboring variant.

## MCP server
**There is no first-party `reactbits` MCP server.** ReactBits explicitly delegates to the **shadcn MCP server** to provide AI-assistant access to their component registry. Verified from https://reactbits.dev/get-started/mcp:

1. Add the registry to `components.json` (snippet above).
2. Initialize the shadcn MCP server for your client:
```bash
# Claude Code
npx shadcn@latest mcp init --client claude
# Cursor
npx shadcn@latest mcp init --client cursor
# VS Code
npx shadcn@latest mcp init --client vscode
```
3. Restart the client. Sample prompts they suggest:
   - "Show me all the available backgrounds from the React Bits registry"
   - "Add the Dither background from React Bits to the page, make it purple"
   - "Add a new section which fades in on scroll using FadeContent from React Bits"
4. In Claude Code, `/mcp` debugs the server.

Reference: https://ui.shadcn.com/docs/mcp. ReactBits’ official MCP page documents the shadcn MCP route; do not invent or install a standalone `@reactbits/mcp` package.

## Component inventory
Enumerated from the docs sidebar (https://reactbits.dev/get-started/introduction).

**Get Started**
- Introduction · Installation · MCP · Index

**Tools** (free in-browser visual editors)
- Background Studio · Shape Magic · Texture Lab

**Text Animations**

- Split Text · Blur Text · Circular Text · Text Type · Shuffle · Shiny Text · Text Pressure · Curved Loop · Fuzzy Text · Gradient Text · Falling Text · Text Cursor · Decrypted Text · True Focus · Scroll Float · Scroll Reveal · ASCII Text · Scrambled Text · Rotating Text · Glitch Text · Scroll Velocity · Variable Proximity · Count Up

**Animations**

- Animated Content · Fade Content · Electric Border · Orbit Images · Pixel Transition · Glare Hover · Antigravity · Logo Loop · Target Cursor · Magic Rings · Laser Flow · Magnet Lines · Ghost Cursor · Gradual Blur · Click Spark · Magnet · Strands (NEW) · Sticker Peel · Pixel Trail · Cubes · Metallic Paint · Noise · Shape Blur · Crosshair · Image Trail · Ribbons · Splash Cursor · Meta Balls · Blob Cursor · Star Border

**Components**

- Animated List · Scroll Stack · Bubble Menu · Magic Bento · Circular Gallery · Reflective Card · Card Nav · Stack · Fluid Glass · Pill Nav · Tilted Card · Masonry · Glass Surface · Dome Gallery · Chroma Grid · Folder · Staggered Menu · Model Viewer · Lanyard · Profile Card · Dock · Gooey Nav · Pixel Card · Carousel · Spotlight Card · Border Glow (NEW) · Flying Posters · Card Swap · Glass Icons · Decay Card · Flowing Menu · Elastic Slider · Counter · Infinite Menu · Stepper · Bounce Cards

**Backgrounds**

- Ferrofluid (NEW) · Lightfall · Liquid Ether · Prism · Dark Veil · Light Pillar · Silk · Floating Lines · Side Rays (NEW) · Light Rays · Pixel Blast · Color Bends · Evil Eye · Line Waves (NEW) · Radar · Soft Aurora · Aurora · Plasma · Plasma Wave · Particles · Gradient Blinds · Grainient · Grid Scan · Beams · Pixel Snow · Lightning · Prismatic Burst · Galaxy · Dither · Faulty Terminal · Ripple Grid · Dot Field (NEW) · Dot Grid · Threads · Hyperspeed · Iridescence · Waves · Grid Distortion · Ballpit · Orb · Letter Glitch · Grid Motion · Shape Grid · Liquid Chrome · Balatro

The current official README states **165+ free components**. The lists above are an illustrative family snapshot, not a frozen acceptance inventory; use `https://reactbits.dev/r/registry.json` or an individual registry item for current names, files, and dependencies. The same README also documents three free creative tools: Background Studio, Shape Magic, and Texture Lab. A separate **React Bits Pro** tier advertises additional components, blocks, and templates; do not assume Pro terms or assets without a license check.

## ReactBits-based design workflow
Use ReactBits as a **visual effect layer**, not as the entire design system. Preserve the target product’s information architecture, brand, content truth, and accessible application primitives; use ReactBits selectively for the moments that benefit from motion or generative visuals.

### Choose a bounded effect stack

| Surface | Good ReactBits role | Guardrail |
|---|---|---|
| Hero background | `Aurora`, `Dither`, `Liquid Ether`, `Particles`, `Lightfall` | Pick one dominant background; keep text contrast and a static fallback. |
| Display headline | `SplitText`, `BlurText`, `Variable Proximity`, `Decrypted Text` | Animate a real heading; preserve readable DOM text and instant first paint. |
| Section reveal | `FadeContent`, `AnimatedContent`, `Scroll Reveal` | Reveal content progressively without making content inaccessible when motion is disabled. |
| Product interaction | `Dock`, `Glare Hover`, `Tilted Card`, `Carousel`, `Magic Bento` | Add interaction only when it clarifies navigation, hierarchy, or exploration. |
| Cursor/ambient accent | `Target Cursor`, `Click Spark`, `Blob Cursor`, `Noise` | Limit scope and intensity; do not replace the normal pointer or keyboard path. |

Do not combine several high-cost WebGL backgrounds, multiple cursor systems, and several perpetual text effects in one viewport. One hero background plus one text treatment plus one focused interaction is a safer default than a catalog showcase.

### Build the design in order

1. Establish layout, type scale, contrast, spacing, responsive behavior, and CTA hierarchy without effects.
2. Add one registry component and verify its exact source, dependency list, variant, and license boundary.
3. Tune props and source styles to the target palette and content; do not copy ReactBits branding or demo copy.
4. Add a static or reduced-motion path before layering scroll, pointer, or shader behavior.
5. Add another effect only when the visual or interaction goal remains unmet; re-run bundle and visual QA after each addition.

### Registry-first implementation

Read the exact registry item before running an install command. For example:

- `https://reactbits.dev/r/BlurText-TS-TW.json` currently lists `motion@^12.23.12`.
- `https://reactbits.dev/r/Aurora-TS-TW.json` currently lists `ogl@^1.0.11`.
- `https://reactbits.dev/r/SplitText-TS-TW.json` currently lists `gsap@^3.13.0` and `@gsap/react@^2.1.2`.
- `https://reactbits.dev/r/Dock-TS-TW.json` currently lists `motion@^12.23.12`.

Check `dependencies`, `registryDependencies`, `files`, and `$schema` in the returned JSON. Choose `TS-CSS` or `TS-TW` when the target is TypeScript, and match the project’s existing styling system rather than introducing Tailwind solely for one effect.

### Accessibility and runtime rules

- Keep the semantic text/content in the DOM; animation is enhancement, not the only readable representation.
- Honor `prefers-reduced-motion: reduce`; disable or simplify nonessential stagger, parallax, cursor, and shader motion.
- Give every interactive component a keyboard path, visible focus, accessible name, and touch-safe target.
- If a component uses browser APIs, canvas, WebGL, or hooks, isolate it behind the target framework’s client/runtime boundary and provide a loading/error/fallback state.
- Keep decorative layers from intercepting input; if pointer interaction requires the canvas, make only noninteractive chrome `pointer-events: none` and restore events on links/buttons.
- Test narrow mobile widths for canvas cost, overflow, text wrapping, and low-power behavior.

### MCP-assisted selection

ReactBits documents the **shadcn MCP server**, not a first-party ReactBits MCP package. After adding the `@react-bits` registry to `components.json`, the documented setup commands are:

```bash
npx shadcn@latest mcp init --client claude
npx shadcn@latest mcp init --client cursor
npx shadcn@latest mcp init --client vscode
```

Use prompts to browse or install a bounded component, then inspect the changed files and registry metadata yourself. MCP output is a candidate, not acceptance evidence. In Claude Code, the ReactBits docs identify `/mcp` as the debug path.

### Acceptance checklist for a ReactBits-inspired page

- Layout and product story work with all effects disabled.
- The selected component variant matches the target stack.
- Dependencies are justified and lockfile changes are understood.
- No proprietary ReactBits demo identity, content, or asset was copied.
- Desktop, tablet, mobile, keyboard, focus, reduced-motion, and loading/error states were exercised.
- WebGL/canvas effects have a bounded cost and fallback.
- Source notices are preserved for copied or substantially modified components under the MIT + Commons Clause terms.

## 3 representative code snippets
Verified by fetching `https://reactbits.dev/r/<Name>-TS-TW.json` (the shadcn registry endpoint). Source is excerpted from the actual `files[].content` payloads.

### A. Text animation — `SplitText` (uses GSAP + ScrollTrigger)
Deps: `gsap@^3.13.0`, `@gsap/react@^2.1.2`. File: `SplitText/SplitText.tsx`.
```tsx
import React, { useRef, useEffect, useState } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SplitText as GSAPSplitText } from 'gsap/SplitText';
import { useGSAP } from '@gsap/react';

gsap.registerPlugin(ScrollTrigger, GSAPSplitText, useGSAP);

export interface SplitTextProps {
  text: string;
  className?: string;
  delay?: number;
  duration?: number;
  ease?: string | ((t: number) => number);
  splitType?: 'chars' | 'words' | 'lines' | 'words, chars';
  from?: gsap.TweenVars;
  to?: gsap.TweenVars;
  threshold?: number;
  rootMargin?: string;
  tag?: 'h1' | 'h2' | 'h3' | 'h4' | 'h5' | 'h6' | 'p' | 'span';
  textAlign?: React.CSSProperties['textAlign'];
  onLetterAnimationComplete?: () => void;
}

const SplitText: React.FC<SplitTextProps> = ({
  text,
  className = '',
  delay = 50,
  duration = 1.25,
  ease = 'power3.out',
  splitType = 'chars',
  from = { opacity: 0, y: 40 },
  to = { opacity: 1, y: 0 },
  threshold = 0.1,
  rootMargin = '-100px',
  tag = 'p',
  textAlign = 'center',
  onLetterAnimationComplete
}) => {
  const ref = useRef<HTMLParagraphElement>(null);
  const animationCompletedRef = useRef(false);
  const onCompleteRef = useRef(onLetterAnimationComplete);
  const [fontsLoaded, setFontsLoaded] = useState<boolean>(false);

  useEffect(() => { onCompleteRef.current = onLetterAnimationComplete; }, [onLetterAnimationComplete]);

  useEffect(() => {
    if (document.fonts.status === 'loaded') setFontsLoaded(true);
    else document.fonts.ready.then(() => setFontsLoaded(true));
  }, []);

  useGSAP(() => {
    if (!ref.current || !text || !fontsLoaded) return;
    if (animationCompletedRef.current) return;
    const el = ref.current as HTMLElement & { _rbsplitInstance?: GSAPSplitText };
    if (el._rbsplitInstance) {
      try { el._rbsplitInstance.revert(); } catch (_) {}
      el._rbsplitInstance = undefined;
    }
    const startPct = (1 - threshold) * 100;
    const marginMatch = /^(-?\d+(?:\.\d+)?)(px|em|rem|%)?$/.exec(rootMargin);
    const marginValue = marginMatch ? parseFloat(marginMatch[1]) : 0;
    const marginUnit  = marginMatch ? marginMatch[2] || 'px' : 'px';
    const sign = marginValue === 0 ? '' : marginValue < 0
      ? `-=${Math.abs(marginValue)}${marginUnit}`
      : `+=${marginValue}${marginUnit}`;
    const start = `top ${startPct}%${sign}`;

    let targets: Element[] = [];
    const assignTargets = (self: GSAPSplitText) => {
      if (splitType.includes('chars') && self.chars?.length) targets = self.chars;
      if (!targets.length && splitType.includes('words') && self.words.length) targets = self.words;
      if (!targets.length && splitType.includes('lines') && self.lines.length) targets = self.lines;
      if (!targets.length) targets = self.chars || self.words || self.lines;
    };
    const splitInstance = new GSAPSplitText(el, {
      type: splitType, smartWrap: true,
      autoSplit: splitType === 'lines',
      linesClass: 'split-line', wordsClass: 'split-word', charsClass: 'split-char',
      reduceWhiteSpace: false,
      onSplit: (self) => {
        assignTargets(self);
        return gsap.fromTo(targets, { ...from },
          { ...to, duration, ease, stagger: delay / 1000,
            scrollTrigger: { trigger: el, start, toggleActions: 'play none none none', once: true },
            onComplete: () => { animationCompletedRef.current = true; onCompleteRef.current?.(); }
          });
      }
    });
    el._rbsplitInstance = splitInstance;
    return () => { splitInstance.revert(); };
  }, { dependencies: [text, delay, duration, ease, splitType, fontsLoaded], scope: ref });

  const Tag = tag;
  return <Tag ref={ref as any} className={`split-parent ${className}`} style={{ textAlign }}>{text}</Tag>;
};

export default SplitText;
```
Basic usage (from docs):
```tsx
<SplitText text="Hello, you!" delay={100} duration={0.6} />
```

### B. Background — `Aurora` (WebGL via `ogl`, custom GLSL shader)
Deps: `ogl@^1.0.11`. File: `Aurora/Aurora.tsx` (key portions; full shader retained).
```tsx
import { useEffect, useRef } from 'react';
import { Renderer, Program, Mesh, Color, Triangle } from 'ogl';

const VERT = `#version 300 es
in vec2 position;
void main() { gl_Position = vec4(position, 0.0, 1.0); }`;

const FRAG = `#version 300 es
precision highp float;
uniform float uTime;
uniform float uAmplitude;
uniform vec3 uColorStops[3];
uniform vec2 uResolution;
uniform float uBlend;
out vec4 fragColor;

vec3 permute(vec3 x){ return mod(((x*34.0)+1.0)*x, 289.0); }
float snoise(vec2 v){
  const vec4 C = vec4(0.211324865405187, 0.366025403784439,
                      -0.577350269189626, 0.024390243902439);
  vec2 i  = floor(v + dot(v, C.yy));
  vec2 x0 = v - i + dot(i, C.xx);
  vec2 i1 = (x0.x > x0.y) ? vec2(1.0,0.0) : vec2(0.0,1.0);
  vec4 x12 = x0.xyxy + C.xxzz; x12.xy -= i1;
  i = mod(i, 289.0);
  vec3 p = permute(permute(i.y + vec3(0.0,i1.y,1.0)) + i.x + vec3(0.0,i1.x,1.0));
  vec3 m = max(0.5 - vec3(dot(x0,x0),dot(x12.xy,x12.xy),dot(x12.zw,x12.zw)), 0.0);
  m = m*m; m = m*m;
  vec3 x = 2.0*fract(p*C.www) - 1.0;
  vec3 h = abs(x) - 0.5; vec3 ox = floor(x+0.5); vec3 a0 = x - ox;
  m *= 1.79284291400159 - 0.85373472095314*(a0*a0 + h*h);
  vec3 g;
  g.x  = a0.x*x0.x + h.x*x0.y;
  g.yz = a0.yz*x12.xz + h.yz*x12.yw;
  return 130.0 * dot(m, g);
}

struct ColorStop { vec3 color; float position; };
#define COLOR_RAMP(colors, factor, finalColor) { \
  int index = 0; \
  for (int i = 0; i < 2; i++) { \
    ColorStop currentColor = colors[i]; \
    bool isInBetween = currentColor.position <= factor; \
    index = int(mix(float(index), float(i), float(isInBetween))); \
  } \
  ColorStop currentColor = colors[index]; \
  ColorStop nextColor = colors[index + 1]; \
  float range = nextColor.position - currentColor.position; \
  float lerpFactor = (factor - currentColor.position) / range; \
  finalColor = mix(currentColor.color, nextColor.color, lerpFactor); }

void main() {
  vec2 uv = gl_FragCoord.xy / uResolution;
  ColorStop colors[3];
  colors[0] = ColorStop(uColorStops[0], 0.0);
  colors[1] = ColorStop(uColorStops[1], 0.5);
  colors[2] = ColorStop(uColorStops[2], 1.0);
  vec3 rampColor; COLOR_RAMP(colors, uv.x, rampColor);
  float height = snoise(vec2(uv.x*2.0 + uTime*0.1, uTime*0.25)) * 0.5 * uAmplitude;
  height = exp(height);
  height = (uv.y*2.0 - height + 0.2);
  float intensity = 0.6 * height;
  float midPoint = 0.20;
  float auroraAlpha = smoothstep(midPoint - uBlend*0.5, midPoint + uBlend*0.5, intensity);
  vec3 auroraColor = intensity * rampColor;
  fragColor = vec4(auroraColor * auroraAlpha, auroraAlpha);
}`;

interface AuroraProps {
  colorStops?: string[];
  amplitude?: number;
  blend?: number;
  time?: number;
  speed?: number;
}

export default function Aurora(props: AuroraProps) {
  const { colorStops = ['#5227FF', '#7cff67', '#5227FF'], amplitude = 1.0, blend = 0.5 } = props;
  const propsRef = useRef<AuroraProps>(props);
  propsRef.current = props;
  const ctnDom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const ctn = ctnDom.current; if (!ctn) return;
    const renderer = new Renderer({ alpha: true, premultipliedAlpha: true /* ...rest of init, render loop, cleanup */ });
    // (full setup creates Triangle geometry, Program with VERT/FRAG, animation frame loop,
    //  resizes uResolution, updates uTime each frame; teardown removes canvas + cancels RAF.)
    return () => { /* cleanup */ };
  }, [amplitude]);

  return <div ref={ctnDom} className="w-full h-full" />;
}
```
> Snippet abbreviated where the body is boilerplate `ogl` init/teardown — full file is 6.4KB in the registry JSON.

### Verified-in-the-wild: `Dither` (WebGL ordered-noise field)
Deps: `three`, `@react-three/fiber`, `@react-three/postprocessing`, `postprocessing` — ~150KB of JS to ship. Component file: `Dither.jsx` (296 LOC) + `Dither.css` (5 LOC).

Key props (defaults):
```jsx
<Dither
  waveSpeed={0.05}
  waveFrequency={3}
  waveAmplitude={0.3}
  waveColor={[0.5, 0.5, 0.5]}   // RGB 0..1 — for violet use [0.55, 0.43, 0.92]
  colorNum={4}                   // posterization steps; 5 = more visible bands
  pixelSize={2}                  // 1 = fine, 4 = chunky retro
  disableAnimation={false}
  enableMouseInteraction={true}
  mouseRadius={1}
/>
```

**Pointer-events trap.** Dither's mouse interaction reads `pointermove` events on its underlying `<canvas>`. If your hero overlays a frosted content card (FUI brackets, etc.) above the canvas, the card eats pointer events and the dither gets a DEAD reactive zone wherever the card sits. Fix is letting events pass through the card chrome while keeping links/buttons clickable:

```css
/* Card root: events bypass it entirely */
.vn-content-box { pointer-events: none; }
/* Re-enable on interactive children only */
.vn-content-box a,
.vn-content-box button,
.vn-content-box input,
.vn-content-box [role="button"],
.vn-content-box [tabindex] { pointer-events: auto; }
```

**Aesthetic read.** Vision-passes this session called it "Akira poster / risograph halftone" rather than "Cyberpunk 2077 neon" — the ordered dither field is more moody/grunge than emissive. To push toward neon: bump `waveColor` brightness (`[0.71, 0.48, 1.0]`), drop `pixelSize` to 1, and add a CSS bloom layer on top.

**When to use Dither vs Lightfall.** Lightfall = SaaS-streaks; Dither = retro-tech / Minecraft / demoscene. Vision audit ranked Dither higher than Lightfall for gaming network heroes specifically because the pixelated/quantized aesthetic maps to Minecraft + modded gaming culture. Use Lightfall on enterprise/network-tier pages, Dither on community/gaming pages.

### C. Interactive component — `Dock` (macOS-style magnifying dock, `motion`)
Deps: `motion@^12.23.12`. File: `Dock/Dock.tsx`.
```tsx
'use client';
import {
  motion, MotionValue, useMotionValue, useSpring, useTransform,
  type SpringOptions, AnimatePresence
} from 'motion/react';
import React, { Children, cloneElement, useEffect, useMemo, useRef, useState } from 'react';

export type DockItemData = {
  icon: React.ReactNode;
  label: React.ReactNode;
  onClick: () => void;
  className?: string;
};

export type DockProps = {
  items: DockItemData[];
  className?: string;
  distance?: number;
  panelHeight?: number;
  baseItemSize?: number;
  dockHeight?: number;
  magnification?: number;
  spring?: SpringOptions;
};

function DockItem({ children, className = '', onClick, mouseX, spring, distance, magnification, baseItemSize, label }) {
  const ref = useRef<HTMLDivElement>(null);
  const isHovered = useMotionValue(0);
  const mouseDistance = useTransform(mouseX, val => {
    const rect = ref.current?.getBoundingClientRect() ?? { x: 0, width: baseItemSize };
    return val - rect.x - baseItemSize / 2;
  });
  const targetSize = useTransform(mouseDistance, [-distance, 0, distance], [baseItemSize, magnification, baseItemSize]);
  const size = useSpring(targetSize, spring);

  return (
    <motion.div
      ref={ref}
      style={{ width: size, height: size }}
      onHoverStart={() => isHovered.set(1)}
      onHoverEnd={() => isHovered.set(0)}
      onClick={onClick}
      className={`relative inline-flex items-center justify-center rounded-full bg-[#120F17] border-neutral-700 border-2 shadow-md ${className}`}
      tabIndex={0} role="button" aria-haspopup="true"
    >
      {Children.map(children, child =>
        React.isValidElement(child) ? cloneElement(child as any, { isHovered }) : child
      )}
    </motion.div>
  );
}

function DockLabel({ children, className = '', isHovered }) {
  const [isVisible, setIsVisible] = useState(false);
  useEffect(() => {
    if (!isHovered) return;
    const unsub = isHovered.on('change', latest => setIsVisible(latest === 1));
    return () => unsub();
  }, [isHovered]);
  return (
    <AnimatePresence>
      {isVisible && (
        <motion.div
          initial={{ opacity: 0, y: 0 }} animate={{ opacity: 1, y: -10 }} exit={{ opacity: 0, y: 0 }}
          transition={{ duration: 0.2 }}
          className={`${className} absolute -top-6 left-1/2 w-fit whitespace-pre rounded-md border border-neutral-700 bg-[#120F17] px-2 py-0.5 text-xs text-white`}
          role="tooltip" style={{ x: '-50%' }}
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  );
}

// (Dock parent wraps items, tracks mouseX via useMotionValue, passes mouseX down to each DockItem;
//  panel height animates between dockHeight and panelHeight on hover. Full file 6.1KB in registry JSON.)
```

## Aesthetic notes
**Dark-first, "creative coding" aesthetic.** The site itself is jet-black (`#120F17`) with neon/violet accents, monospace code overlays, and large GSAP-driven kinetic type — the visual language is closer to demoscene / shader-art / Awwwards-style portfolio sites than to enterprise UI kits. Heavy use of:
- **WebGL & shaders** (Aurora, Plasma, Liquid Ether, Iridescence, Dither, Hyperspeed, Galaxy, Ferrofluid…)
- **Glassmorphism** (Glass Surface, Fluid Glass, Glass Icons)
- **Generative / noise / particle effects** (Particles, Ballpit, Pixel Trail, Noise, Meta Balls)
- **Kinetic typography** (Split Text, Text Pressure, Variable Proximity, Scrambled, Glitch)
- **Tactile interactions** (Sticker Peel, Magnet, Blob/Splash/Target/Ghost Cursor, Click Spark)

Vibe summary: bold, dark, futuristic, "make your landing page look expensive." Minimalism is not the goal — visual impact is. Pairs well with neon/gradient brand palettes and product launches.

## License & attribution
**MIT + Commons Clause v1.0** (verified from `https://raw.githubusercontent.com/DavidHDev/react-bits/main/LICENSE.md`, © 2026 David Haz). Plain English:
- ✅ Free for any use, including commercial, when embedded in your application/website/product.
- ❌ You may **not sell, sublicense, or redistribute the components themselves** — neither alone, in a bundle, nor as a port to another framework.
- Standard MIT no-warranty clause applies.
- Attribution: not explicitly required in user-facing UI, but the MIT notice must be preserved in copies/substantial portions of the source. A paid **React Bits Pro** tier exists ("Get Pro" link) offering 100+ extra components, 158+ blocks, 8+ templates (terms unverified — separate license likely).

## When to reach for ReactBits
Reach for ReactBits when the brief is **"make this landing/hero page visually distinctive"** — especially for marketing sites, product launches, portfolios, agency homepages, hackathon demos, or an above-the-fold moment that benefits from an animated background plus kinetic text. Its current catalog is particularly useful for shader/WebGL backgrounds, generative textures, animated typography, cursor effects, and decorative interaction. Prefer a different source or native project primitives when the requirement is ordinary app UI such as forms, dashboards, tables, or dense data workflows; combine ReactBits with the target design system instead of using it as a replacement.

## URLs
- https://reactbits.dev/tools
- https://reactbits.dev/r/registry.json
- https://reactbits.dev/
- https://reactbits.dev/get-started/introduction
- https://reactbits.dev/get-started/installation
- https://reactbits.dev/get-started/mcp
- https://reactbits.dev/text-animations/split-text
- https://reactbits.dev/r/SplitText-TS-TW.json
- https://reactbits.dev/r/BlurText-TS-TW.json
- https://reactbits.dev/r/Aurora-TS-TW.json
- https://reactbits.dev/r/Dock-TS-TW.json
- https://api.github.com/repos/DavidHDev/react-bits
- https://raw.githubusercontent.com/DavidHDev/react-bits/main/LICENSE.md
- https://raw.githubusercontent.com/DavidHDev/react-bits/main/README.md
- https://ui.shadcn.com/docs/mcp (referenced for MCP setup)
