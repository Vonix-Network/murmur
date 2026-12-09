# Copy & text concern (antislop-copywriting)

Depth for prose: headlines, CTAs, tone, value propositions, and the patterns that make AI writing easy to spot. Each pattern has **the pattern**, **why it reads as AI**, a **before** and **after**, and the governing rule.

Two rules govern everything below:

- **Never invent facts** (R-17, R-36, R-38). A rewrite adds no fact, name, number, date, quote, or citation that is not in the source text or supplied by the user. Specificity comes from the source or the user; if a sentence needs real detail to work, ask for it or write the plain version without it.
- **Do not over-sterilize.** Avoiding AI patterns is half the job. Copy with no voice is as obviously machine-made as copy full of tells (R-37). When a user supplies a voice, keep it.

## Tone & voice

- **Empty AI vocabulary** — unlock, elevate, empower, delve, showcase, testament, landscape (abstract), journey, robust, game-changer, next-level, seamless, cutting-edge, revolutionary. Signals intent to impress, not inform. Before: "Unlock the power of seamless collaboration to elevate your team's journey to the next level." After: "Work with your team in one shared space." (R-16, R-36)
- **Significance inflation** — "the future of X", "marking a pivotal moment", "a testament to", "revolutionizing", "a new era of". Ceremony where content should be. After: "Our platform cuts the time your team spends on status meetings." (R-36, C-5)
- **Empty claims and social proof with no evidence** — "Trusted by thousands of teams", "industry-leading", "world-class". A trust claim without evidence fills the space a real customer name or use case should occupy. Fix: name real customers or cut the claim entirely (R-17, R-18, R-36).
- **Weasel attributions** — "Experts say", "industry observers", "leading analysts believe", no one named. Name the source or cut the sentence (R-36).
- **Persuasive authority tropes** — "at its core", "the real question is", "what really matters", "fundamentally", "the deeper issue". Restate an ordinary point with ceremony. (R-36)
- **Chatbot closers** — "I hope this helps!", "Let me know if you have any questions", "Would you like me to expand on this?". Conversation artifacts pasted into a deliverable. (R-36)
- **Fake-candid openers** — "Honestly?", "Let's be honest", "Here's the thing", "Real talk". Manufactured intimacy; a person being honest just says the thing. (R-36)
- **Signposting announcements** — "Let's dive in", "Here's what you need to know", "Without further ado". Meta-commentary with a tutorial-script feel. (R-36)
- **All-caps emphasis** — a whole clause in caps inside a paragraph. A blunt instrument for manufactured urgency; it flattens the real peaks. Not a ban: a genuine headline, a deliberate shout in a shouting voice, or one accent cap can keep its caps. (R-36; R-06 covers uppercase labels as design)
- **Actorless passive** — "the decision was made to sunset the free tier", "mistakes were made". Deletes the actor and the accountability. Fix: "We rewrote the pricing page to show the new tiers." Not a ban: passive is right when the actor is unknown, irrelevant, or deliberately withheld ("the server was restarted at 03:00"). (R-02)
- **Inanimate subject, human verb** — "the data tells us", "the dashboard understands", "the roadmap wants to focus on retention". Sounds active while naming nobody. Not a ban: ordinary product verbs are fine ("the report shows", "the form submits"); the tell is a verb needing a mind behind it. (R-02, R-16)

## Rhythm & structure

- **Rule of three overuse** — every idea forced into a group of three. Real lists have the number of items the content requires. (R-05, R-36)
- **Negative parallelism and tailing negations** — "It's not just X, it's Y", "Not only X but also Y", and clipped fragments ("no guessing", "no wasted motion"). (R-36)
- **Aphorism formulas** — "X is the language of Y", "efficiency becomes a trap when". Reusable formulas that sound profound without precision. (R-36)
- **Staccato drama** — a run of short declarative fragments to manufacture a punchline. One short sentence for emphasis is fine; a run sounds engineered. (R-36)
- **Synonym cycling** — swapping synonyms to dodge repetition: "the protagonist faces a challenge, the main character must adapt, the central figure persists". Human writers repeat the clearest word. (R-36)
- **False ranges** — "from X to Y" where X and Y are not on a meaningful scale ("from onboarding to scale", "from first click to final invoice, and everything in between"). (R-36)

## Honesty & evidence

- **Fabricated specifics** — invented numbers, testimonials, names, dates, features that look realistic. Worse than a vague claim because it reads as honest while being false; a defect even when it sounds more human. Fix: no real customer means no number and no quote (R-17, R-18, R-36, R-38, C-5).
- **Speculative gap-filling** — "the company was likely founded in the 1990s", "she maintains a low profile". A guess dressed as fact. Fix: say the details are not documented, or omit the sentence. (R-17, R-36)
- **Generic positive conclusion** — "The future looks bright", "Exciting times lie ahead", "a major step in the right direction". Fix: cut it, end on the last concrete fact. (R-36)

## Hygiene & markdown

- **Em dashes** (`—`) — one of the most reliable AI tells and forbidden outright (R-02). Replace in rough order of preference: period (new sentence), comma (tight aside), colon (introduce an explanation), parentheses (true aside), or restructure. Also catch spaced em dashes (` — `) and double hyphens (` -- `) used the same way. Before: "The policy — announced without warning — affects thousands of workers." After: "The policy, announced without warning, affects thousands of workers." False positive: many editors use em dashes deliberately; an em dash alone is not proof. Voice sample: surface it under R-37 (name the character, name the rule, ask) and match its frequency only if the owner keeps it. Never keep or cut silently.
- **Boldface overuse** — every key term bolded mechanically. Emphasis everywhere is emphasis nowhere. Carve-out: the `**FORBIDDEN**` / `**REQUIRED**` markers inside the rules themselves are documentation convention. (R-36)
- **Excessive quotation marks** — long text studded with quotes, scare quotes, quotes as default emphasis or hedging. Not a ban: dialogue, real citations, and titles keep their quotes; one scare quote for a real reason is fine. (R-36)
- **Inline-header lists** — items starting with a bolded header and colon ("- **User Experience:** The UX has been improved"). The header restates the item. Carve-out: the `- **Tell:**` / `- **Why:**` / `- **Fix:**` headers that structure the skill docs are convention. (R-36)
- **Emojis in headings** — decoration emoji leading headings or bullets ("🚀 Launch", "💡 Key insight"). Carries no information. (R-36)
- **Filler phrases** — "In order to" for "to", "Due to the fact that" for "because", "At this point in time" for "now", "It is important to note that" for nothing. (R-36)
- **Excessive hedging** — stacked qualifiers ("could potentially possibly", "may perhaps"). One qualifier does the work. (R-36)

## Derived text is where slop re-enters after you have been careful

A pipeline that assembles a summary from source fields ("Title · modid X ·
version Y") still produces slop if that string lands in a slot rendered as prose.
Three defects recur, all invisible in the generator and obvious on the page:

- **Markdown leaks into plain-text slots.** A lead line rendered escaped shows
  literal `**bold**`, doubled backticks from wrapping an already-quoted id
  (`` (``antarchy``) ``), or a raw link. Fix in the generator by stripping markup,
  not by switching the slot to render markdown — a derived string should never be
  able to restyle the page top.
- **Machine data is pasted verbatim into sentences.** A JSON fragment mid-sentence
  (`{"type":"...","amount":5000}`) is a database row, not prose. Format the data
  (`5,000 FE`) rather than leaving the dump.
- **Fragments masquerade as sentences.** Extracted or concatenated text that
  starts mid-clause and ends without punctuation reads as broken, even when every
  word is true.

The governing rule: **a derived summary is a data value, not writing.** If a slot
needs real prose, a human writes it and the generator refuses to publish without
one. Nothing in the pipeline should be able to fill a prose slot by assembly.

## What NOT to flag

A clean human writer can hit several of these with no AI involved. Not reliable indicators on their own:

- Perfect grammar and consistent style (professionals and edited writers exist).
- Mixed casual and formal registers (often a real person).
- "Bland" or "robotic" prose with none of the specific tells, which is just dry writing.
- Formal vocabulary: AI overuses *specific* words, not all fancy ones. Do not flatten a precise word for sounding brainy.
- Common transition words in isolation (one "however" is not a tell; a pile is).
- Curly quotes alone (macOS, Word, and most CMSes auto-curl by default).
- Em dashes alone (editors and journalists use them; evidence only inside a cluster).
- One short emphatic sentence (flag staccato only when several fragments appear in a row).
- Unsourced claims (most of the web is unsourced; lack of citations proves nothing).
- Secondhand text: do not rewrite phrases inside quotations, titles, proper names, or examples where the phrase is being discussed rather than used.

**Look for clusters, not isolated tells.** A single em dash means nothing; em dashes plus rule of three plus a generic conclusion is a confession.

## Signs of human writing (preserve these)

Over-editing destroys what makes copy sound human. Lean toward leaving prose alone when you see:

- Specific, unusual, hard-to-fabricate detail (a real address, a weird quote). LLMs round off specifics; humans hoard them.
- Mixed feelings and unresolved tension ("I think this is mostly good, but it bothers me").
- Dated, era-bound references, slang, and in-jokes tied to a year and subculture.
- Variety in sentence length (AI drifts toward an even mid-length cadence).
- Genuine asides and self-corrections.

## Voice calibration (optional)

If the user provides a sample of their own writing, match it before rewriting:

1. Read the sample first: sentence lengths, vocabulary, paragraph openings, punctuation, recurring phrases.
2. Match those habits instead of merely deleting AI patterns. Do not upgrade casual words or regularize deliberate quirks.
3. The sample outranks this skill's style rules, except where R-02 applies. A sample using em dashes is a direction, so it goes through R-37's conflict protocol, and you match its frequency only if the owner keeps it. R-02 applies in full to any copy the user did not authorize.

Without a sample, use the defaults above. Matching the author beats scrubbing the tell.

## Draft, audit, final

1. **Draft.** Rewrite applying the patterns. Check it reads naturally aloud, varies sentence length, prefers specific detail and simple constructions, keeps the right register.
2. **Audit.** Answer two questions briefly: "What makes this obviously AI generated?" and "Does it state any fact, name, number, date, or citation that is not in the source?" A fabrication is a defect even when it sounds more human than the vague original.
3. **Final.** Revise to address both answers. Check for em and en dashes one last time (R-02). A hit means the draft is not done.

## Copywriting skill checklist (every line must be true)

- No fabricated numbers, testimonials, names, dates, or claims; everything real or a labeled placeholder (R-17, R-18, R-36, R-38)
- Buzzwords from R-16 and the empty-vocabulary list replaced with specific, evidenced language
- No em dashes in the output (R-02); a user sample's voice surfaced under R-37 and kept only if the owner kept it
- No excessive quotation marks: quotes only where they carry meaning (R-36)
- No all-caps emphasis clauses: emphasis written into the sentence (R-36)
- Every sentence names its actor where a real subject was available (R-02, R-16)
- CTAs specific to the action, not generic templates (R-15)
- No AI-rhythm tells: no forced rule of three, no negative parallelism, no staccato drama, no aphorism formulas, no false ranges (R-36)
- Voice present, not a sterile default (R-37)
- Read aloud: sounds like a person wrote it, not like a model padded it
