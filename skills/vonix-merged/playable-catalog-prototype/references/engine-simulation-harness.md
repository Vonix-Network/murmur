# Engine simulation before claiming a prototype works

A prototype that renders is not a prototype that works. Load the game script in
a headless DOM shim and run full matches — no browser needed for logic.

```js
// Node shim — verifies logic without a browser
function mkEl(){return{className:"",innerHTML:"",style:{},textContent:"",title:"",
  scrollTop:0,scrollHeight:0,disabled:false,onclick:null,children:[],
  appendChild(c){this.children.push(c)},querySelectorAll(){return []}};}
let byId={}; global.window=global;
global.document={getElementById(i){return byId[i]||(byId[i]=mkEl())},
  createElement(){return mkEl()},querySelectorAll(){return []}};
global.setTimeout=(f)=>{global.__pending=f;}   // capture async turns, drive manually
eval(src);
```

Then loop: play greedily, end turn, drain `global.__pending` to advance the
opponent, repeat. Run 300–400 matches and report win rate, median length,
stalls, and average damage per action.

## The four metrics, and what each one implicates

- **Action rate** — % of the player's turns where any move was legal. Anything
  below ~95% means the player is being silently blocked. This is the single
  highest-yield metric; a 34% action rate is a common result and always hides a
  real defect.
- **Win rate** — a lopsided rate points at an asymmetry between the two sides
  (shared resource pool, one side drawing from a fresh reserve, turn-order bias).
- **Stalls** — matches exceeding your turn cap. Must be 0.
- **Damage per action** — if the player attacks every turn but this is tiny, the
  legal-move filter is choosing badly.

Treat a suspicious value as a bug in the GAME, not the sim, and go looking.

## Auditing advertised vs implemented mechanics

Measure how much of the generated behaviour the engine actually performs before
building anything interactive on top of it. Generated text easily outruns the
engine — a 134-card set can carry effect text on a third of its moves that
resolves to nothing.

```python
# Any move whose text matches a mechanic regex must yield that mechanic.
for card in cards:
    for mv in card.moves:
        eff = effect_for(mv)
        for pattern, key in KNOWN_IMPLIED:
            if re.search(pattern, mv.text) and key not in eff:
                missing.append(f"{card.name}/{mv.name} advertises {key}")
assert not missing, f"{len(missing)} unimplemented mechanics: {missing[:6]}"
```

Make that a permanent gate: it converts "the card says X" from prose into an
assertion, and it catches new text templates the generator adds later.

## The subtler class: right effect, wrong duration

An engine can **parse** an effect and **apply it to the wrong duration**. A
shield cleared on the caster's own end step never blocks anything, because
nothing attacks on your own turn. A "next attack" debuff cleared at end of turn
expires on a passed turn without ever firing.

Sweep every timed effect against the question *whose* step advances it, and test
the observable consequence rather than the field being set — asserting
`shield > 0` right after the play passes even when the shield is cleared before
it can ever matter.

## When most moves are decorative, say so first

"A test run" against an engine where a third of the buttons do nothing is not a
meaningful test. Report the ratio before building on top of it — the honest
framing is worth more to the owner than a green suite.
