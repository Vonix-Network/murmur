# Compiled static export — invisible-content bug & fix

From a WebXpress session (2026-07-17): took a built Next.js export (only `index.html` +
`_next/static/*`, no `src/`, no `package.json`), generated brand assets, and dispatched
Grok headless to wire them in. Grok returned `Verdict: PASS` but the served page rendered
with ALL content invisible.

## Root cause
The export's markup carries Framer-Motion-style inline reveal wrappers:

```html
<div class="..." style="opacity:0;transform:translateY(22px)"> ... </div>
```

In a normally-hydrated Next.js app, the client bundle animates these to `opacity:1` on
scroll. But when the export is served statically (or the JS bundle doesn't mount the
animation runtime for that subtree), nothing ever flips them — so every section sits at
`opacity:0` forever. The DOM is fully present (`grep` for `<img src>` succeeds), which
gives false confidence.

## Verify-don't-trust checklist (run this, not grep)
Serve the folder, then in a browser:
```js
getComputedStyle(document.querySelector('h1')).opacity   // must be "1", never "0"
document.querySelectorAll('[style*="opacity:0"]').length   // expect 0 after fix
[...document.images].map(i=>({src:i.src.split('/').pop(),w:i.naturalWidth,h:i.naturalHeight,complete:i.complete}))
```
And screenshot the live page (`browser_vision`) — DOM presence is NOT rendered proof.

## The fix (two layers, both required)
1. CSS force-reveal fallback in `<head>` — beats the inline style:
```css
[style*="opacity:0"],[style*="opacity: 0"]{opacity:1!important;transform:none!important}
```
2. A valid JS safety net. CRITICAL SYNTAX TRAP: a broken attempt wrote
   `function reveal(){...}` immediately followed by `"use strict";` with no separator →
   `SyntaxError` killed the entire `<script>`, so force-reveal never ran. Use a clean IIFE:
```js
<script id="wx-reveal-fallback">(function(){
  try{
    function forceReveal(){
      document.querySelectorAll('[style*="opacity:0"],[style*="opacity: 0"]').forEach(function(el){
        el.style.opacity="1"; el.style.transform="none";
      });
    }
    forceReveal();
    window.addEventListener("load", forceReveal);
    setTimeout(forceReveal, 1500);
    if(!window.matchMedia||!window.matchMedia("(prefers-reduced-motion: reduce)").matches){
      var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add("wx-in");io.unobserve(e.target);}})},{threshold:0.12});
      document.querySelectorAll("[data-wx-reveal]").forEach(function(el){io.observe(el);});
    }
  }catch(e){}
})();</script>
```

## Square-asset blowup (companion bug)
Generated 1024x1024 PNGs dropped into a `width:100%;height:auto` frame with no height cap
→ the square stretches to full column width (looked screen-filling). Cap it:
```css
.wx-media-frame{display:flex;justify-content:center;align-items:center;max-height:520px}
.wx-media-frame .wx-media{width:auto;max-width:100%;max-height:520px;height:auto;object-fit:contain}
```

## Lazy-load gotcha
Above-the-fold `loading="lazy"` images may report `naturalWidth:0, complete:false` in a
headless browser that doesn't scroll → they look broken. Remove `loading="lazy"` from
hero/section images that should show immediately.
