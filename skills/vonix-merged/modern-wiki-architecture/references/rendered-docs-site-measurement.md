# Rendered docs-site measurement

The static gates (`scripts/verify_docs_site.py`) prove structure. These probes
prove what a reader actually sees. Run them over CDP against the built site and
again against the deployed URL.

## Layout overflow, with element attribution

A page-level number alone sends you hunting. Report *which* element exceeds the
viewport and whether an ancestor already scrolls it — an offender inside
`overflow-x:auto` is intentional, an offender with no such ancestor is the bug.

```js
(function(){
  var vw = document.documentElement.clientWidth, out = [];
  document.querySelectorAll('*').forEach(function(el){
    var r = el.getBoundingClientRect();
    if (r.right > vw + 0.5 && r.width > 0) {
      var p = el.parentElement, clipped = false;
      while (p && p !== document.body) {
        var ox = getComputedStyle(p).overflowX;
        if (ox === 'auto' || ox === 'scroll' || ox === 'hidden') { clipped = true; break; }
        p = p.parentElement;
      }
      if (!clipped) out.push({tag: el.tagName, cls: String(el.className).slice(0,40),
        right: Math.round(r.right), w: Math.round(r.width),
        txt: (el.textContent||'').trim().slice(0,45)});
    }
  });
  return JSON.stringify({vw: vw, n: out.length, offenders: out.slice(0,12)});
})()
```

Check the header separately — `document.querySelector('.md-header').getBoundingClientRect().right`
minus `clientWidth`. The body can be clean while a fixed header still overflows.

Sweep 390 / 768 / 1440. A single breakpoint is how you ship a phone-only bug.

## Contrast per text role, in both schemes

Reading one computed colour is not enough: the failure is usually a *role*
(links, active nav, TOC, callout titles, badges) rather than body text. Resolve
the nearest ancestor with a non-transparent background and compute the ratio.

**Parse the colour notation properly — a naive digit-grab is the trap here.**
Chrome returns anything computed through `color-mix()`, `oklch()` or a modern
`rgba()` as `color(srgb 0.96 0.97 0.98 / 0.88)`, whose channels are 0..1. A
`/\.\d+/g` grab reads those as 0..255, so every translucent surface (a
`backdrop-filter` header, a tinted callout, an overlay) reports a **false**
contrast failure and you go re-tokenising colours that were already fine. Treat
alpha as part of the value: composite a translucent foreground and background
over their real backdrop before computing luminance.

```js
(function(){
  function parse(c){
    if(!c) return null;
    var m=c.match(/^color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*\/\s*([\d.]+))?\)/);
    if(m) return {rgb:[+m[1],+m[2],+m[3]].map(function(v){return Math.round(v*255);}),
                  a:m[4]===undefined?1:+m[4]};
    m=c.match(/^rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)/);
    if(m) return {rgb:[+m[1],+m[2],+m[3]], a:m[4]===undefined?1:+m[4]};
    return null;
  }
  function over(fg,bg,a){return fg.map(function(v,i){return Math.round(v*a+bg[i]*(1-a));});}
  function lum(c){var a=c.map(function(v){v/=255;
    return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);});
    return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2];}
  function ratio(f,b){var L1=lum(f),L2=lum(b),
    hi=Math.max(L1,L2),lo=Math.min(L1,L2);return (hi+0.05)/(lo+0.05);}
  var rootBg=parse(getComputedStyle(document.documentElement).backgroundColor)
             ||{rgb:[255,255,255],a:1};
  function bgOf(el){
    var stack=[],e=el;
    while(e){var p=parse(getComputedStyle(e).backgroundColor);
      if(p&&p.a>0){stack.push(p); if(p.a>=1) break;}
      e=e.parentElement;}
    var acc=rootBg.rgb;
    for(var i=stack.length-1;i>=0;i--) acc=over(stack[i].rgb,acc,stack[i].a);
    return acc;
  }
  var out=[];
  [['body p','paragraph'],['article td','table cell'],['.md-nav__item','nav item'],
   ['.md-nav__item--active','nav active'],['code','inline code'],
   ['.admonition-title','callout title'],['article h2','heading'],
   ['.md-breadcrumbs a','breadcrumb'],['pre code','code block'],
   ['.md-toc a','toc link'],['.md-toc a.active','toc active'],
   ['.badge','badge'],['footer.md-footer','footer'],
   ['a','link'],['.header-nav a','header nav']].forEach(function(p){
    var el=document.querySelector(p[0]); if(!el) return;
    var cs=getComputedStyle(el), fg=parse(cs.color); if(!fg) return;
    var bg=bgOf(el);
    out.push({what:p[1], ratio:+ratio(fg.a<1?over(fg.rgb,bg,fg.a):fg.rgb,bg).toFixed(2)});
  });
  return JSON.stringify(out);
})()
```

AA for normal text is 4.5:1. Run with the theme seeded **before navigation**
(`Page.addScriptToEvaluateOnNewDocument` writing `localStorage`), otherwise you
measure one scheme twice.

**Prove the checker can still fail before you believe a pass.** A contrast probe
that has just been rewritten to stop producing false positives is now an
unknown quantity: temporarily set one text token to something obviously dark on
dark (e.g. `--text-muted` to `#3a4152`), rebuild, and require the probe to go
red with the expected roles named. Restore the token and re-run to green. A gate
whose only observable behaviour is `PASS` is indistinguishable from a gate that
measures nothing — and the honest-negative-control step is what separates the two.
Apply the same reasoning to any verification you just repaired.

## Search actually filtering

Opening the panel renders a default list, so a non-zero hit count proves nothing.
Drive the input and require the count to *change*:

```js
(function(){var i=document.getElementById('search-input');
  i.value = 'a-key-unique-to-a-deep-page';
  i.dispatchEvent(new Event('input', {bubbles:true}));})()
```

Then assert, in order: a narrow term returns fewer hits than the default list;
the first hit points at the page that actually documents it; a nonsense string
returns zero and shows an empty state; `ArrowDown` produces exactly one
`.sel`; `Escape` closes the panel.

A query returning zero because the term is *missing from the index* looks
identical to a working search that found nothing. When a key that is visibly on
the page returns zero hits, inspect the index entry directly (`len(entry['b'])`)
before touching ranking or the tokenizer.

## Navigation and theme persistence

Click a nav item and assert both `location.pathname` and the article `<h1>`
changed. Then toggle the theme, navigate again, and assert the choice survived —
a toggle that resets on every page load looks correct in a single-page check.

## Mobile drawer

```js
// hidden, then opens, then still inside the viewport
!nav.classList.contains('open')
document.getElementById('nav-toggle').click()
(function(){var r=nav.getBoundingClientRect();
  return r.left>=0 && r.right<=document.documentElement.clientWidth;})()
```

## Screenshot discipline

Capture each state with the palette seeded pre-navigation, at desktop and 390px.
For a long page use `Page.getLayoutMetrics` → `cssContentSize` and clip to a sane
height (a 20k-word page will not fit). A screenshot proves the state you named,
not that the page is correct — pair every image with the numeric probe above.

## Honest reporting

Name the probe behind every number ("computed contrast on 13 text roles, both
schemes, worst 5.22:1"). A claim like "looks good" after a build is the exact
substitute this skill exists to prevent, and a defect found by a probe is cheaper
than one the owner finds later.
