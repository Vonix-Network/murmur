# Gaming/community platform template patterns — Egamlio study

Use this reference when redesigning a gaming-network, esports marketplace, community hub, or account dashboard. Captured from the Pixner Egamlio template showcase (`https://pixner.net/react-egamlio/`) on 2026-07-03.

## Provenance and limitations

- The Pixner showcase page exposes static screenshots for all demos under `assets/images/*.PNG` and advertises the template as **NextJS + TypeScript + SwiperJS + Bootstrap HTML5/CSS3**.
- The linked live deployment (`https://egamlio.vercel.app/...`) returned Vercel `404: DEPLOYMENT_NOT_FOUND` during inspection, so do **not** assume the runtime routes are currently accessible.
- Learn from the screenshot/page architecture and visible UI patterns. Do **not** copy proprietary template code or reproduce screenshot art directly.
- High-signal screenshots inspected: `index.PNG`, `index-4.PNG`, `index-5.PNG`, `dashboard-orders.PNG`, `dashboard-personal-info.PNG`, `dashboard-invoices.PNG`, `dashboard-payment.PNG`, `dashboard-password.PNG`.
- OCR/design extraction surfaced headings such as “Sport Coaching Platform,” “Hire a Pro Coach,” “Take your game to the next level,” “Find your esports coach and win,” plus dashboard pages for orders, personal details, invoices, payment methods, and password/security.

## Visual DNA

The useful pattern is not “purple gaming site.” It is **marketplace-grade game UI**: a full-screen hero promise, oversized character/product art, bright action CTA, and a complete account area that makes the user believe there is a real platform behind the landing page.

Observed palette family:

- Deep navy / violet base: `#1C1F4E`, `#242950`, `#241B63`, `#302086`
- Brighter violet: `#4C4B9F`, `#4E1E97`, `#9E70B6`
- Electric cyan: `#09C7D1`, `#29B1C2`, `#42AFC5`
- Punch accents: red/pink around `#AB2222`, `#B72D4C`
- Soft text/surface neutrals: `#C3C2CB`, `#C4C1D5`

Shape language:

- Big full-viewport hero with nav overlaid or tightly attached.
- Diagonal energy shapes, blob/arc panels, angular image masks, and large game-character cutouts.
- Rounded cards in the dashboard, but more angular/high-energy presentation in marketing heroes.
- Bright cyan/violet accents used as game-energy signals, not everywhere.

Typography/rhythm:

- Huge compressed/uppercase hero statements.
- Short “promise” lines: “take your game to the next level,” “find your coach,” “hire a pro.”
- Body copy stays short; visual proof carries most of the persuasion.
- Section rhythm alternates hero → proof/cards → catalog/list → CTA, not text-heavy editorial blocks.

## Homepage pattern extraction

### Base homepage / marketplace hero

Core pattern: **marketplace promise + browse/hire action + hero character art**.

Reusable structure:

1. Brand/nav with product categories.
2. Eyebrow: platform category (“Esport coaching platform”).
3. Huge outcome headline (“Hire a pro coach” / “take your game…”).
4. One-sentence value prop.
5. Primary CTA to browse/search.
6. Visual: large gamer/coach/character collage, not abstract dashboard art.

For Vonix: make this “Join the network / claim your profile / browse live servers,” with a player/profile/build collage rather than generic purple SaaS art.

### Fourth homepage / performance hero

Core pattern: **aspirational improvement story**.

- Headline frames the visitor as leveling up.
- Background and foreground art create motion/competition energy.
- Works well when the product sells transformation, training, ranking, achievements, or progression.

For Vonix: use this for “Build your legacy across every server” or “Level up your place in the network.” Pair with XP bar, rank badge, player stats, build spotlight, and live server presence.

### Fifth homepage / search/discovery hero

Core pattern: **find the right person/resource and win**.

- Hero copy emphasizes discovery/search.
- Strong candidate for marketplace/search UX: coaches, products, clans, servers, friends, builds.
- The design works because the user instantly understands the action: search, choose, join/book/buy.

For Vonix: adapt to “Find your server, squad, build, and community.” Put search/player/server discovery above the fold rather than burying it in nav.

## Dashboard/account pattern extraction

Egamlio’s dashboard screenshots are important because they make the marketing page feel backed by a real app. The pattern is reusable for any gaming platform account area.

### Shared dashboard shell

- Breadcrumb/header: `Home » Pages » User Dashboard` style context at top.
- Left user card/sidebar: avatar/profile identity (“WILLIS MYERS”) plus navigation.
- Main panel changes per route; the shell stays consistent.
- Dashboard routes inspected: orders, personal info, invoices, payment, password.

For Vonix Social:

- Left card should show avatar, handle, rank, level/XP, primary server, supporter status.
- Sidebar nav: Overview, Profile, Feed, Friends/DMs, Minecraft Stats, Ranks/Donations, Orders/Invoices, Security.
- Keep the account shell visually connected to the marketing homepage so “Create account” feels like entering a real product.

### Orders / invoices

Patterns:

- Compact table or list with columns: ID, date, item/details, creator/coach, status/actions.
- Filter control near heading (“All” / “Status”).
- Status badge wording is explicit (“Finished,” “Completed”).
- Rows are calm and repetitive; the dashboard should feel trustworthy, not flashy.

For Vonix:

- Orders → donations/purchases/rank dispatch history.
- Invoices → downloadable receipts, payment type, status, action buttons.
- Replace “coach” with “server,” “rank,” “package,” or “supporter perk.”

### Personal info / account settings

Patterns:

- Display personal details as labeled fields first, not a blank form.
- Account settings (language, timezone, status) are grouped separately.
- Email addresses/security sit in their own sections.

For Vonix:

- Show Minecraft UUID/link status, Discord link status, email, timezone, privacy, profile URL, rank visibility, feed visibility.
- Use read-display rows with “Edit” affordances instead of giant always-editing forms.

### Payment methods

Patterns:

- Payment method tab/segmented control: credit card / debit card / PayPal.
- Form fields grouped under the active method.
- Trust/security copy should be nearby even if the visual is game-branded.

For Vonix:

- Saved methods, Tebex/payments provider, supporter subscription, donation receipts.
- Separate “payment method” from “rank/perk delivery” status so support tickets are easier.

### Password/security

Patterns:

- Single focused card: current password, new password, confirm password.
- Keep destructive/security actions quiet and legible.
- Use primary button only for the final update action.

For Vonix:

- Add 2FA/passkey/social-login status, recent sessions, and linked accounts, but keep the top password form compact.

## How to apply this to Vonix

The Egamlio lesson for Vonix is: **landing pages feel modern when the account/product surface is visible and complete**. Do not stop at a beautiful hero. Show the dashboard primitives a user will actually get.

Recommended Vonix homepage modules:

1. **Hero:** “One identity for every server, post, rank, and memory.” Visual stack: profile card + feed post + server status + rank badge + XP progress.
2. **Live proof strip:** players online, servers up, latest post/build, recent supporter.
3. **Discovery/search band:** “Find your server / friends / builds” with command-palette/search UI.
4. **Platform bento:** Profiles, Feed, Friends/DMs, Stats, Ranks/Donations, Events/Builds.
5. **Dashboard preview:** mini account shell with left profile card and three panels: profile, purchases/rank dispatch, security.
6. **Community spotlight:** Build of the Week as a social post with avatar, server tag, likes/comments, and “View on Social.”
7. **Final CTA:** primary = Create Profile / Join Social, secondary = Browse Servers, tertiary = Discord.

## Component mapping from this skill

- Hero atmosphere: ReactBits `Aurora`/`Dither` or CSS-only dither if another shader already exists.
- Hero/product cards: Aceternity `Spotlight`/`CardSpotlight`/`HoverBorderGradient` style, but restrain glow so text stays readable.
- Live proof: Magic UI `NumberTicker`, `AnimatedList`, `Marquee`.
- How-it-connects visual: Magic UI `AnimatedBeam`.
- Feature platform grid: Magic UI bento grid / shadcn card grid.
- Dashboard shell: shadcn/Radix primitives; Tremor-style tables for orders/invoices; no heavy decorative motion inside forms/tables.
- Forms/tabs: Radix/shadcn Tabs, Select, Dialog, Form; use strict focus states and quiet surfaces.

## Pitfalls

- **Do not copy template code or art.** Use the pattern language and rebuild in Vonix tokens/components.
- **Do not over-flash dashboards.** Marketing can be energetic; account/billing/security screens should be calmer and trustworthy.
- **Do not make Discord the main CTA if Social is the platform.** Discord can be a secondary community bridge.
- **Avoid generic dashboard mockups.** Real labels like player handles, ranks, stats, posts, server names, and receipt statuses create product belief.
- **If live demo routes are dead, say so.** Treat screenshot extraction as visual reference, not verified runtime behavior.

## Verification checklist for future redesigns

- Render desktop + mobile screenshots for hero, bento/platform section, dashboard preview, and account forms.
- Confirm no horizontal overflow from animated marquees, glows, or oversized art.
- Verify live stats use skeletons/loading states instead of fake zeros/em-dashes.
- Vision-audit with the question: “Does this feel like a real gaming/community webapp platform or just a server splash page?”
- For dashboard previews, verify status badges, table actions, focus rings, and empty states are visible and legible.
