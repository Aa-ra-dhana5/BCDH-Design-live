// Generates a plain HTML/CSS/vanilla-JS export of the approved cyan design,
// for handing to a WordPress developer (Elementor HTML widgets / theme templates).
// No React, no build step needed to view it — open static-export/index.html directly.
const esbuild = require("esbuild")
const fs = require("fs")
const path = require("path")

const ROOT = path.join(__dirname, "..")
const OUT = path.join(ROOT, "static-export")
const ASSETS = path.join(OUT, "assets")

// ---- load data.ts (TS) + playlist.json without a full TS toolchain ----
const tmpData = path.join(ROOT, ".tmp-data.cjs")
esbuild.buildSync({ entryPoints: [path.join(ROOT, "src/data.ts")], outfile: tmpData, bundle: true, platform: "node", format: "cjs" })
const data = require(tmpData)
fs.unlinkSync(tmpData)
const playlist = require(path.join(ROOT, "src/playlist.json"))
const icons = require("./icons.json")

const { nav, LOGO_URL, ABOUT_HERO_IMAGE, SHOP_URL, SPOTIFY_PLAYLIST, YOUTUBE, SOUNDCLOUD, heroTrack, rituals, ownTracks, platforms, faqs, stats, supporters, feedback, blogPosts, contact, aboutFaqs } = data

function cx(...xs) { return xs.filter(Boolean).join(" ") }
// On WordPress these become real permalinks (/about/, /playlist/, ...). For this flat
// static-file preview, link to the actual .html files instead so navigation works locally.
const PAGE_FILE = { "/": "index.html", "/about": "about.html", "/playlist": "playlist.html", "/blog": "blog.html", "/contact": "contact.html" }
const href = (p) => PAGE_FILE[p] || p
function icon(name, cls) {
  let s = icons[name]
  s = s.replace(/\swidth="\d+"/, "").replace(/\sheight="\d+"/, "")
  s = s.replace(/class="[^"]*"/, `class="${cls}"`)
  return s
}

// ---- exact tailwind-merge output captured live from the dev server, so static buttons match pixel-for-pixel ----
const BTN = {
  heroPlay: "group/button inline-flex shrink-0 items-center justify-center border border-transparent bg-clip-padding text-sm font-medium whitespace-nowrap transition-all outline-none select-none [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4 bg-primary text-primary-foreground hover:bg-primary/80 gap-1.5 h-11 rounded-lg px-5",
  heroOutline: "group/button inline-flex shrink-0 items-center justify-center border bg-clip-padding text-sm font-medium whitespace-nowrap transition-all outline-none select-none [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4 border-border hover:bg-muted hover:text-foreground dark:border-input dark:bg-input/30 gap-1.5 h-11 rounded-lg bg-card px-5",
  headerListen: "group/button inline-flex shrink-0 items-center justify-center border border-transparent bg-clip-padding font-medium whitespace-nowrap transition-all outline-none select-none [&_svg]:pointer-events-none [&_svg]:shrink-0 bg-primary text-primary-foreground hover:bg-primary/80 gap-1 text-[0.8rem] [&_svg:not([class*='size-'])]:size-3.5 h-9 rounded-lg px-4",
  tonightOutline: "group/button inline-flex items-center justify-center border bg-clip-padding text-sm font-medium whitespace-nowrap transition-all outline-none select-none [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4 border-border hover:bg-muted hover:text-foreground dark:border-input dark:bg-input/30 gap-1.5 h-10 shrink-0 rounded-lg bg-card px-4",
  mobileListen: "group/button inline-flex shrink-0 items-center justify-center border border-transparent bg-clip-padding text-sm font-medium whitespace-nowrap transition-all outline-none select-none [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4 bg-primary text-primary-foreground hover:bg-primary/80 gap-1.5 h-11 w-full rounded-lg",
  newsletterPlay: "group/button inline-flex shrink-0 items-center justify-center border border-transparent bg-clip-padding text-sm font-medium whitespace-nowrap transition-all outline-none select-none [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4 gap-1.5 mt-8 h-11 rounded-lg bg-white px-5 text-primary hover:bg-white/90",
  newsletterSubmit: "group/button inline-flex shrink-0 items-center justify-center border border-transparent bg-clip-padding text-sm font-medium whitespace-nowrap transition-all outline-none select-none [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4 gap-1.5 h-11 rounded-lg bg-ink text-on-ink hover:bg-ink-2 disabled:opacity-60 disabled:pointer-events-none",
  playlistPlay: "group/button inline-flex shrink-0 items-center justify-center border border-transparent bg-clip-padding text-sm font-medium whitespace-nowrap transition-all outline-none select-none [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4 bg-primary text-primary-foreground hover:bg-primary/80 gap-1.5 h-11 rounded-lg px-5",
  playlistFollow: "group/button inline-flex shrink-0 items-center justify-center border bg-clip-padding text-sm font-medium whitespace-nowrap transition-all outline-none select-none [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4 border-border hover:bg-muted hover:text-foreground dark:border-input dark:bg-input/30 gap-1.5 h-11 rounded-lg bg-card px-5",
  contactSend: "group/button inline-flex shrink-0 items-center justify-center border border-transparent bg-clip-padding text-sm font-medium whitespace-nowrap transition-all outline-none select-none [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4 bg-primary text-primary-foreground hover:bg-primary/80 gap-1.5 h-11 rounded-lg px-6",
  blogLoadMore: "group/button inline-flex shrink-0 items-center justify-center border bg-clip-padding text-sm font-medium whitespace-nowrap transition-all outline-none select-none [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4 border-border hover:bg-muted hover:text-foreground dark:border-input dark:bg-input/30 gap-1.5 h-10 rounded-lg bg-card px-5",
  aboutListenLink: "group/button inline-flex shrink-0 items-center justify-center border border-transparent bg-clip-padding text-sm font-medium whitespace-nowrap transition-all outline-none select-none [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4 bg-primary text-primary-foreground hover:bg-primary/80 gap-1.5 h-10 rounded-lg px-4",
  playerLoad: "group/button inline-flex shrink-0 items-center justify-center border border-transparent bg-clip-padding font-medium whitespace-nowrap transition-all outline-none select-none [&_svg]:pointer-events-none [&_svg]:shrink-0 bg-primary text-primary-foreground hover:bg-primary/80 gap-1 text-[0.8rem] [&_svg:not([class*='size-'])]:size-3.5 h-7 px-2.5 rounded-lg",
  playerOpen: "group/button inline-flex shrink-0 items-center justify-center border border-transparent bg-clip-padding font-medium whitespace-nowrap transition-all outline-none select-none [&_svg]:pointer-events-none [&_svg]:shrink-0 hover:bg-muted hover:text-foreground gap-1 text-[0.8rem] [&_svg:not([class*='size-'])]:size-3.5 h-7 px-2.5 rounded-lg",
}
const INPUT = "w-full min-w-0 border border-input px-2.5 py-1 text-base transition-colors outline-none placeholder:text-muted-foreground focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 md:text-sm dark:bg-input/30 h-11 rounded-lg bg-card"
const TEXTAREA = "flex field-sizing-content min-h-16 w-full border border-input px-2.5 py-2 text-base transition-colors outline-none placeholder:text-muted-foreground focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 md:text-sm dark:bg-input/30 rounded-lg bg-card"
const LABEL = "flex items-center gap-2 text-sm leading-none font-medium select-none"

// ---- framed-grid primitives (mirrors src/components/site.tsx) ----
const toneClass = { canvas: "bg-background", soft: "bg-soft", ink: "bg-ink text-on-ink", primary: "bg-primary text-primary-foreground" }
const railClass = { canvas: "border-border", soft: "border-border", ink: "border-ink-2", primary: "border-white/20" }

function section({ id, tone = "canvas", index, label, aside, body, className }) {
  return `<section ${id ? `id="${id}"` : ""} class="scroll-mt-14 border-b ${railClass[tone]} ${toneClass[tone]}">
  <div class="relative mx-auto max-w-[1200px] border-x ${railClass[tone]}">
    <span class="cross -bottom-[6px] -left-[6px] z-10"></span>
    <span class="cross -right-[6px] -bottom-[6px] z-10"></span>
    ${label ? `<div class="flex h-11 items-center justify-between border-b px-6 font-mono text-[11px] tracking-[0.14em] uppercase md:px-10 ${railClass[tone]} ${tone === "ink" ? "text-on-ink-muted" : tone === "primary" ? "text-white/70" : "text-muted-foreground"}">
      <span>${index} <span class="mx-1.5 opacity-50">/</span> ${label}</span>
      ${aside || ""}
    </div>` : ""}
    <div class="${className || ""}">${body}</div>
  </div>
</section>`
}
const mono = (t, cls = "") => `<p class="font-mono text-[11px] tracking-[0.14em] uppercase ${cls}">${t}</p>`
const h2 = (t, cls = "") => `<h2 class="font-heading text-[34px] leading-[1.08] text-balance md:text-[48px] ${cls}">${t}</h2>`
const sectionIntro = (title, body, tone) => `<div class="grid gap-6 px-6 py-14 md:grid-cols-2 md:px-10 md:py-20">
  ${h2(title)}
  ${body ? `<div class="self-end md:max-w-md md:justify-self-end ${tone === "ink" ? "text-on-ink-muted" : "text-muted-foreground"}">${body}</div>` : ""}
</div>`

function pageHero({ crumb, eyebrow, title, body, aside }) {
  return section({
    body: `<div class="flex h-11 items-center gap-2 border-b border-border px-6 font-mono text-[11px] tracking-[0.14em] text-muted-foreground uppercase md:px-10">
      <a href="${href("/")}" class="hover:text-foreground">Home</a>
      <span class="opacity-50">/</span>
      <span class="text-foreground">${crumb}</span>
    </div>
    <div class="grid ${aside ? "md:grid-cols-[1.3fr_1fr]" : ""}">
      <div class="px-6 py-14 md:px-10 md:py-20 ${aside ? "md:border-r md:border-border" : ""}">
        ${mono(eyebrow, "text-primary")}
        <h1 class="mt-5 font-heading text-[40px] leading-[1.04] text-balance md:text-[60px]">${title}</h1>
        ${body ? `<div class="mt-6 max-w-xl text-[17px] leading-relaxed text-muted-foreground">${body}</div>` : ""}
      </div>
      ${aside ? `<div class="border-t border-border bg-soft md:border-t-0">${aside}</div>` : ""}
    </div>`,
  })
}

function rating(n) {
  return `<span class="flex items-center gap-1" aria-label="Rated ${n} of 5">${[1, 2, 3, 4, 5].map((i) => `<span class="size-1.5 rounded-[1px] ${i <= n ? "bg-primary" : "bg-input"}"></span>`).join("")}</span>`
}

function playButton(track, tone = "light") {
  return `<button type="button" class="grid size-9 shrink-0 place-items-center rounded-lg border transition-colors ${tone === "ink" ? "border-on-ink/20 text-on-ink hover:border-glow hover:text-glow" : "border-border bg-card text-primary hover:border-primary"}" aria-label="Play ${track.title} by ${track.artist}" data-play data-id="${track.id}" data-title="${track.title.replace(/"/g, "&quot;")}" data-artist="${track.artist.replace(/"/g, "&quot;")}" data-length="${track.length}">${icon("Play", "ml-0.5 size-3.5 fill-current")}</button>`
}

function logo() {
  return `<img src="${LOGO_URL}" alt="Best Chill & Deep House Vibes" width="135" height="30" class="h-[30px] w-auto" />`
}

function header(active) {
  return `<header class="sticky top-0 z-40 border-b border-border bg-background/90 backdrop-blur-md">
  <div class="relative mx-auto flex h-16 max-w-[1200px] items-center justify-between border-x border-border px-6 md:px-10">
    <a href="${href("/")}" aria-label="Best Chill & Deep House Vibes, home">${logo()}</a>
    <nav class="hidden items-center gap-8 text-sm text-muted-foreground md:flex">
      ${nav.map((n) => `<a href="${href(n.to)}" class="transition-colors hover:text-foreground ${active === n.to ? "text-foreground" : ""}">${n.label}</a>`).join("\n      ")}
      <a href="${SHOP_URL}" target="_blank" rel="noopener noreferrer" class="flex items-center gap-1 transition-colors hover:text-foreground">Shop ${icon("ArrowUpRight", "size-3.5")}</a>
    </nav>
    <div class="flex items-center gap-2">
      <button type="button" class="${BTN.headerListen}" data-play data-id="${heroTrack.id}" data-title="${heroTrack.title}" data-artist="${heroTrack.artist}" data-length="${heroTrack.length}">${icon("Play", "fill-current")} Listen</button>
      <button type="button" class="grid size-9 place-items-center rounded-lg border border-border md:hidden" aria-label="Menu" id="menu-btn" aria-expanded="false">
        ${icon("Menu", "size-4 menu-icon-open")}
        ${icon("X", "size-4 menu-icon-close hidden")}
      </button>
    </div>
  </div>
  <nav id="mobile-nav" class="hidden border-t border-border bg-background md:hidden">
    ${nav.map((n) => `<a href="${href(n.to)}" class="block border-b border-border px-6 py-3.5 text-sm ${active === n.to ? "text-primary" : ""}">${n.label}</a>`).join("\n    ")}
    <a href="${SHOP_URL}" target="_blank" rel="noopener noreferrer" class="block px-6 py-3.5 text-sm">Shop &#8599;</a>
  </nav>
</header>`
}

function footer() {
  const listen = [...platforms.map((p) => ({ l: p.name, h: p.href })), { l: "Shop", h: SHOP_URL }]
  return `<footer class="bg-soft pb-24 md:pb-0">
  <div class="mx-auto grid max-w-[1200px] gap-10 border-x border-border px-6 py-14 md:grid-cols-[1.5fr_1fr_1fr] md:px-10">
    <div>
      ${logo()}
      <p class="mt-4 max-w-xs text-sm text-muted-foreground">Independent deep house label from Leipzig. Hand-picked since 1999.</p>
    </div>
    <div>
      ${mono("Listen", "text-muted-foreground")}
      <ul class="mt-4 space-y-2 text-sm">
        ${listen.map((p) => `<li><a href="${p.h}" target="_blank" rel="noopener noreferrer" class="hover:text-primary">${p.l}</a></li>`).join("\n        ")}
      </ul>
    </div>
    <div>
      ${mono("Label", "text-muted-foreground")}
      <ul class="mt-4 space-y-2 text-sm">
        ${nav.map((n) => `<li><a href="${href(n.to)}" class="hover:text-primary">${n.label}</a></li>`).join("\n        ")}
        <li><a href="https://www.bestchilldeephouse.com/impressum/" class="hover:text-primary">Impressum</a></li>
        <li><a href="https://www.bestchilldeephouse.com/privacy-policy/" class="hover:text-primary">Datenschutzerkl&auml;rung</a></li>
      </ul>
    </div>
  </div>
  <div class="border-t border-border">
    <p class="mx-auto max-w-[1200px] border-x border-border px-6 py-4 font-mono text-[11px] tracking-[0.14em] text-muted-foreground uppercase md:px-10">&copy; Best Chill Deep House &middot; Leipzig &middot; Since 1999</p>
  </div>
</footer>`
}

function newsletterBand(index = "07", title = "Reclaim your focus. And your evenings.") {
  return section({
    id: "newsletter", tone: "primary", index, label: "The list",
    body: `<div class="grid gap-12 px-6 py-14 md:grid-cols-2 md:px-10 md:py-20">
      <div>
        ${h2(title)}
        <p class="mt-6 max-w-md leading-relaxed text-white/80">New hand-picked tracks, mixes and seasonal event dates, sent quietly and only when something genuinely worth hearing lands.</p>
        <button type="button" class="${BTN.newsletterPlay}" data-play data-id="${heroTrack.id}" data-title="${heroTrack.title}" data-artist="${heroTrack.artist}" data-length="${heroTrack.length}">${icon("Play", "fill-current")} Press play now</button>
      </div>
      <form class="newsletter-form flex flex-col gap-4 self-center rounded-xl bg-white/10 p-6 ring-1 ring-white/20" data-newsletter-form>
        <div class="form-fields flex flex-col gap-4">
          <label for="nl-email-${index}" class="font-medium text-sm">Let the good ones come to you</label>
          <input id="nl-email-${index}" type="email" required placeholder="Enter your email address" class="${INPUT} border-0" />
          <div class="flex items-start gap-3">
            <input id="nl-consent-${index}" type="checkbox" required class="mt-1 size-4 shrink-0 rounded-[4px] border border-white/70 accent-white" />
            <label for="nl-consent-${index}" class="text-sm leading-snug font-normal text-white/85">I agree to receive occasional emails and can unsubscribe anytime.</label>
          </div>
          <button type="submit" class="${BTN.newsletterSubmit}">Send me the music</button>
          <p class="text-center text-xs text-white/70">Occasional drops only. Zero spam. Unsubscribe in one click.</p>
        </div>
        <div class="form-done hidden flex-col justify-center gap-3">
          ${icon("Check", "size-7")}
          <p class="font-heading text-2xl">You&rsquo;re on the list.</p>
          <p class="text-white/80">Check your inbox to confirm. Then go press play.</p>
        </div>
      </form>
    </div>`,
  })
}

const LIVE = "https://www.bestchilldeephouse.com"
const OG_IMAGE = LIVE + "/wp-content/uploads/2026/04/home_banner_two-1720x580.webp"
const strip = (t) => String(t).replace(/&mdash;/g, "-").replace(/&amp;/g, "&").replace(/&rsquo;/g, "'").replace(/&middot;/g, "·").replace(/&ldquo;|&rdquo;/g, '"')
const attr = (t) => String(t).replace(/&(?!amp;|mdash;|rsquo;|middot;|ldquo;|rdquo;)/g, "&amp;").replace(/"/g, "&quot;")

// Structured data. Only facts that already appear on the live site are used.
function schema({ path, name, crumb, faq }) {
  const org = { "@type": "Organization", "@id": LIVE + "/#org", name: "Best Chill & Deep House Vibes", url: LIVE + "/", logo: LOGO_URL, sameAs: [SPOTIFY_PLAYLIST, YOUTUBE, SOUNDCLOUD].filter(Boolean) }
  const graph = [org, { "@type": "WebSite", "@id": LIVE + "/#website", url: LIVE + "/", name: "Best Chill & Deep House Vibes", publisher: { "@id": LIVE + "/#org" } }]
  if (crumb) graph.push({ "@type": "BreadcrumbList", itemListElement: [{ "@type": "ListItem", position: 1, name: "Home", item: LIVE + "/" }, { "@type": "ListItem", position: 2, name: crumb, item: LIVE + path }] })
  if (faq && faq.length) graph.push({ "@type": "FAQPage", mainEntity: faq.map((f) => ({ "@type": "Question", name: strip(f.q), acceptedAnswer: { "@type": "Answer", text: strip(f.a).replace(/<[^>]+>/g, "") } })) })
  return `<script type="application/ld+json">${JSON.stringify({ "@context": "https://schema.org", "@graph": graph })}</script>`
}

function layout({ title, description, active, body, extraHead = "", path = "/", robots = "index, follow, max-image-preview:large", ld = "" }) {
  const t = attr(title), d = attr(description)
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<!-- SEO head: canonical URLs, social tags and structured data are included so this export can be checked
     as it will be indexed. Paths match the live WordPress site; keep them identical when integrating. -->
<title>${t}</title>
<meta name="description" content="${d}" />
<meta name="robots" content="${robots}" />
<link rel="canonical" href="${LIVE}${path}" />
<meta property="og:type" content="website" />
<meta property="og:site_name" content="Best Chill &amp; Deep House Vibes" />
<meta property="og:title" content="${t}" />
<meta property="og:description" content="${d}" />
<meta property="og:url" content="${LIVE}${path}" />
<meta property="og:image" content="${OG_IMAGE}" />
<meta name="twitter:card" content="summary_large_image" />
<link rel="stylesheet" href="assets/site.css" />
${ld}
${extraHead}
</head>
<body class="min-h-svh bg-background text-foreground antialiased">
${header(active)}
<main>
${body}
</main>
${footer()}
<div id="player-bar"></div>
<div id="mobile-listen-bar"></div>
<script src="assets/site.js"></script>
</body>
</html>`
}

// ---------------------------------------------------------------------------
// HOME
// ---------------------------------------------------------------------------
function turntableSvg() {
  const grooves = Array.from({ length: 10 }, (_, i) => 108 - i * 7)
  return `<svg viewBox="0 0 420 330" class="h-auto w-full max-w-[440px]" fill="none" aria-hidden="true">
  <rect x="10" y="10" width="400" height="310" rx="14" class="stroke-foreground/25" stroke-width="1.25" />
  <rect x="22" y="22" width="376" height="286" rx="9" class="stroke-foreground/10" />
  <circle cx="176" cy="165" r="128" class="stroke-foreground/30" stroke-width="1.25" />
  <g class="spin-slow">
    <circle cx="176" cy="165" r="118" class="stroke-foreground/45" stroke-width="1.25" />
    ${grooves.map((r) => `<circle cx="176" cy="165" r="${r}" stroke="var(--glow)" stroke-opacity="${(0.35 + (108 - r) / 220).toFixed(3)}" stroke-width="0.9" />`).join("\n    ")}
    <circle cx="176" cy="165" r="34" fill="var(--accent)" stroke="var(--glow)" stroke-width="1.25" />
    <path d="M176 140 a25 25 0 0 1 22 13" stroke="var(--primary)" stroke-width="1.25" stroke-linecap="round" />
  </g>
  <circle cx="176" cy="165" r="3.5" class="fill-foreground/60" />
  <circle cx="352" cy="62" r="18" class="stroke-foreground/40" stroke-width="1.25" />
  <circle cx="352" cy="62" r="6" class="stroke-foreground/40" stroke-width="1.25" />
  <path d="M352 62 L340 218 L282 254" class="stroke-foreground/60" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
  <rect x="266" y="248" width="26" height="12" rx="2" transform="rotate(-30 279 254)" class="stroke-foreground/60" stroke-width="1.5" />
  <circle cx="352" cy="280" r="10" class="stroke-foreground/30" stroke-width="1.25" />
  <circle cx="320" cy="280" r="10" class="stroke-foreground/30" stroke-width="1.25" />
  <text x="40" y="298" class="fill-foreground/40 font-mono text-[10px] tracking-widest">33&#8531; RPM</text>
</svg>`
}

function homeHero() {
  const t = heroTrack
  return section({
    id: "top",
    body: `<div class="grid md:grid-cols-[1.15fr_1fr]">
      <div class="px-6 py-16 md:border-r md:border-border md:px-10 md:py-24">
        ${mono("Independent deep house label &middot; Leipzig &middot; Est. 1999", "text-primary")}
        <h1 class="mt-6 font-heading text-[44px] leading-[1.02] text-balance md:text-[68px]">Close the forty tabs <span class="text-primary">in your head.</span></h1>
        <p class="mt-7 max-w-lg text-[17px] leading-relaxed text-muted-foreground">Stop burning fifteen minutes skipping through sterile lo-fi to find one good track. Warm, slow-burning deep and melodic house, hand-picked by a real DJ, so your shoulders drop and your evenings feel like yours again.</p>
        <div class="mt-9 flex flex-wrap gap-3">
          <button type="button" class="${BTN.heroPlay}" data-play data-id="${t.id}" data-title="${t.title}" data-artist="${t.artist}" data-length="${t.length}">${icon("Play", "fill-current")} Play &ldquo;${t.title}&rdquo;</button>
          <a href="${SPOTIFY_PLAYLIST}" target="_blank" rel="noopener noreferrer" class="${BTN.heroOutline}">Listen free on Spotify ${icon("ArrowUpRight", "")}</a>
        </div>
        <p class="mt-4 text-sm text-muted-foreground">Free on Spotify, YouTube and SoundCloud. Nothing to sign up for.</p>
      </div>
      <div class="flex flex-col border-t border-border bg-soft md:border-t-0">
        <div class="grid flex-1 place-items-center px-8 py-10">${turntableSvg()}</div>
        <div class="flex items-center gap-4 border-t border-border bg-card px-6 py-4 md:px-8">
          ${playButton(t)}
          <div class="min-w-0 flex-1">
            ${mono("Start here", "text-muted-foreground")}
            <p class="mt-0.5 truncate font-medium">${t.title} <span class="font-normal text-muted-foreground">&middot; ${t.artist}</span></p>
          </div>
          <span class="font-mono text-xs text-muted-foreground tabular-nums">${t.length}</span>
        </div>
      </div>
    </div>
    <div class="grid grid-cols-2 border-t border-border md:grid-cols-[auto_repeat(4,1fr)_1.4fr]">
      <div class="col-span-2 flex items-center border-b border-border px-6 py-4 md:col-span-1 md:border-r md:border-b-0 md:px-10">
        ${mono("INSCT support from", "text-muted-foreground")}
      </div>
      ${supporters.map((s, i) => `<div class="flex items-center px-6 py-4 text-[15px] font-medium md:border-r md:border-border ${i % 2 === 0 ? "border-r border-border" : ""} ${i < 2 ? "border-b border-border md:border-b-0" : ""}">${s}</div>`).join("\n      ")}
      <div class="col-span-2 flex items-center gap-2 border-t border-border px-6 py-4 text-[15px] md:col-span-1 md:border-t-0">
        <span class="size-1.5 rounded-full bg-glow"></span>
        <span class="font-medium">In rotation on Pure FM Berlin</span>
      </div>
    </div>`,
  })
}

function homeStats() {
  return section({
    tone: "soft",
    body: `<div class="grid grid-cols-2 md:grid-cols-4">
      ${stats.map((s, i) => `<div class="px-6 py-9 md:px-10 ${i % 2 === 0 ? "border-r border-border" : ""} ${i < 2 ? "border-b border-border md:border-b-0" : ""} ${i === 1 ? "md:border-r" : ""}">
        <p class="font-heading text-[40px] leading-none text-foreground">${s.n}</p>
        ${mono(s.l, "mt-3 text-muted-foreground")}
      </div>`).join("\n      ")}
    </div>`,
  })
}

const benefitsData = [
  { icon: "SkipForward", t: "End the skip spiral", d: "Press play once and leave your phone alone. Long, smooth transitions mean nothing yanks you out of the zone." },
  { icon: "Headphones", t: "Three hours, unbroken", d: "Warm, hypnotic basslines hold the room steady while you design, write or build, without ear fatigue." },
  { icon: "Sparkles", t: "100% human taste", d: "Algorithms optimise for average. Every track is chosen by Bryzant, who has been digging since 1999." },
  { icon: "Moon", t: "Your evenings, back", d: "Shift from high-alert work mode into golden-hour cooking, late drives, and nights that feel like yours." },
]
function homeBenefits() {
  return section({
    index: "01", label: "What changes",
    body: `${sectionIntro("What changes when you stop skipping.", `<p class="self-end text-muted-foreground md:max-w-md md:justify-self-end">Built for people who notice the lighting in a room, the warmth of a bassline, and the exact second a bad transition breaks their focus.</p>`)}
    <div class="grid border-t border-border sm:grid-cols-2 lg:grid-cols-4">
      ${benefitsData.map(({ icon: ic, t, d }, i) => `<div class="border-border px-6 py-9 md:px-8 ${i < 3 ? "border-b lg:border-b-0" : ""} ${i % 2 === 0 ? "sm:border-r" : ""} ${i === 1 ? "lg:border-r" : ""} ${i === 2 ? "sm:border-b-0" : ""}">
        <div class="flex items-center justify-between">
          ${icon(ic, "size-5 text-primary")}
          <span class="font-mono text-xs text-muted-foreground">0${i + 1}</span>
        </div>
        <p class="mt-10 text-lg font-medium tracking-tight">${t}</p>
        <p class="mt-2 text-sm leading-relaxed text-muted-foreground">${d}</p>
      </div>`).join("\n      ")}
    </div>`,
  })
}

function homeListeningRoom() {
  return section({
    id: "listen", tone: "ink", index: "02", label: "The listening room", aside: `<span class="hidden sm:inline">Hand-picked &middot; Spotify</span>`,
    body: `<div class="px-6 py-14 md:px-10 md:py-20">
      <div class="grid gap-6 md:grid-cols-2">
        ${h2("Test-drive your next headspace.")}
        <p class="self-end text-on-ink-muted md:max-w-md md:justify-self-end">Don&rsquo;t take our word for it. Pick your moment, hit play, and notice the difference in the first fifteen seconds.</p>
      </div>
      <div class="mt-12 overflow-hidden rounded-xl border border-ink-2 bg-ink-2/40">
        <div class="grid md:grid-cols-[240px_1fr]">
          <div class="flex border-b border-ink-2 md:flex-col md:border-r md:border-b-0" role="tablist" id="ritual-tabs">
            ${rituals.map((r, i) => `<button type="button" role="tab" data-ritual="${r.key}" aria-selected="${i === 0}" class="ritual-tab relative flex-1 px-4 py-3.5 text-left text-sm transition-colors md:flex-none md:px-5 md:py-4 ${i === 0 ? "bg-ink-2 text-on-ink" : "text-on-ink-muted hover:text-on-ink"}">
              ${i === 0 ? `<span class="absolute inset-x-0 bottom-0 h-0.5 bg-glow md:inset-y-0 md:right-auto md:h-auto md:w-0.5"></span>` : ""}
              <span class="font-medium">${r.label}</span>
              <span class="mt-0.5 hidden font-mono text-[11px] text-on-ink-muted md:block">${r.tracks.length} tracks</span>
            </button>`).join("\n            ")}
          </div>
          <div role="tabpanel" id="ritual-panel">${ritualPanel(rituals[0])}</div>
        </div>
      </div>
    </div>`,
  })
}
function ritualPanel(r) {
  return `<p class="border-b border-ink-2 px-5 py-4 text-on-ink md:px-6">${r.when}</p>
  <div class="grid grid-cols-[2.5rem_1fr_auto] gap-4 border-b border-ink-2 px-5 py-2.5 font-mono text-[11px] tracking-[0.14em] text-on-ink-muted uppercase md:grid-cols-[2.5rem_1.2fr_1fr_auto] md:px-6">
    <span>#</span><span>Title</span><span class="hidden md:block">Artist</span><span>Time</span>
  </div>
  <ul>
    ${r.tracks.map((t) => `<li class="grid grid-cols-[2.5rem_1fr_auto] items-center gap-4 border-b border-ink-2/70 px-5 py-3 last:border-b-0 hover:bg-ink-2/50 md:grid-cols-[2.5rem_1.2fr_1fr_auto] md:px-6">
      ${playButton(t, "ink")}
      <span class="min-w-0"><span class="block truncate text-on-ink">${t.title}</span><span class="block truncate text-sm text-on-ink-muted md:hidden">${t.artist}</span></span>
      <span class="hidden truncate text-sm text-on-ink-muted md:block">${t.artist}</span>
      <span class="font-mono text-xs text-on-ink-muted tabular-nums">${t.length}</span>
    </li>`).join("\n    ")}
  </ul>`
}

function feedbackCard(f) {
  return `<figure class="flex h-full flex-col rounded-xl border border-border bg-card p-6">
    <div class="flex items-center justify-between">
      ${mono(f.source === "YouTube" ? "Listener" : "DJ &amp; radio feedback", "text-muted-foreground")}
      ${f.rating ? rating(f.rating) : ""}
    </div>
    <blockquote class="mt-5 flex-1 text-[17px] leading-snug tracking-tight">&ldquo;${f.quote}&rdquo;</blockquote>
    <figcaption class="mt-6 border-t border-border pt-4">
      <p class="text-sm font-medium">${f.who}${f.where ? `<span class="font-normal text-muted-foreground"> &middot; ${f.where}</span>` : ""}</p>
      <p class="mt-1 truncate font-mono text-[11px] text-muted-foreground">${f.track}</p>
    </figcaption>
  </figure>`
}

function homeHeard() {
  return section({
    tone: "soft", index: "03", label: "Heard by the right people",
    body: `<div class="grid md:grid-cols-[1fr_1.55fr]">
      <div class="border-b border-border px-6 py-14 md:border-r md:border-b-0 md:px-10 md:py-20">
        <div class="md:sticky md:top-24">
          ${h2(`We make some of it. <span class="text-primary">The DJs noticed.</span>`)}
          <p class="mt-6 leading-relaxed text-muted-foreground">INSCT is Bryzant&rsquo;s own deep house project. Its releases sit on the playlist next to the artists we rate, and go out to DJs and radio stations across Europe before release day.</p>
          <ul class="mt-8 divide-y divide-border border-y border-border">
            ${ownTracks.map((t) => `<li class="flex items-center gap-4 py-3">
              ${playButton(t)}
              <div class="min-w-0 flex-1"><p class="truncate">${t.title}</p><p class="truncate text-sm text-muted-foreground">${t.artist}</p></div>
              <span class="font-mono text-xs text-muted-foreground tabular-nums">${t.length}</span>
            </li>`).join("\n            ")}
          </ul>
        </div>
      </div>
      <div class="px-6 py-14 md:px-10 md:py-20">
        <div class="grid gap-4 sm:grid-cols-2">${feedback.map(feedbackCard).join("\n        ")}</div>
        <p class="mt-6 text-xs leading-relaxed text-muted-foreground">DJ and radio comments from Inflyte promo campaigns for INSCT releases, 2025&ndash;2026, quoted as written. &ldquo;Support from&rdquo; means the DJ or their team rated or downloaded the promo.</p>
      </div>
    </div>`,
  })
}

function homeOrigin() {
  const steps = [
    { y: "1999", t: "A fold-out table at the Leipzig weekend market", d: "One crate of twelve-inches, a hand-painted sign, and two friends, Bryzant one of them, arguing about every record that went in." },
    { y: "Then", t: "The stall became a label", d: "And earned its place among the most respected independent names in Central Europe&rsquo;s underground deep house scene." },
    { y: "Today", t: "Same filter, every track", d: "Releases from Germany, Portugal, West Africa and Japan, seasonal nights in Leipzig, Berlin and Hamburg, and a playlist picked by hand." },
  ]
  return section({
    index: "04", label: "Since 1999",
    body: `<div class="grid gap-8 px-6 py-14 md:grid-cols-2 md:px-10 md:py-20">
      ${h2(`Algorithms optimise for average. <span class="text-primary">Humans curate for soul.</span>`)}
      <div class="self-end md:max-w-md md:justify-self-end">
        <p class="leading-relaxed text-muted-foreground">No office, no distributor. Just two friends who couldn&rsquo;t agree on which records deserved a place in the crate. More than 25 years later, Bryzant still uses the same filter.</p>
        <p class="mt-6 border-l-2 border-primary pl-4 text-lg font-medium tracking-tight">If it doesn&rsquo;t make your shoulders drop and your pulse slow down, it doesn&rsquo;t make the cut.</p>
      </div>
    </div>
    <ol class="grid border-t border-border md:grid-cols-3">
      ${steps.map((s, i) => `<li class="px-6 py-9 md:px-10 ${i < 2 ? "border-b border-border md:border-r md:border-b-0" : ""}">
        <p class="font-heading text-[40px] leading-none text-primary">${s.y}</p>
        <p class="mt-6 font-medium">${s.t}</p>
        <p class="mt-2 text-sm leading-relaxed text-muted-foreground">${s.d}</p>
      </li>`).join("\n      ")}
    </ol>`,
  })
}

function homeEverywhere() {
  return section({
    tone: "soft", index: "05", label: "Listen everywhere",
    body: `${sectionIntro("Tired of digging through noise for one real track?", `<p class="self-end text-muted-foreground md:max-w-md md:justify-self-end">Join the 24,000+ people who saved the playlist, and bring the same warmth to whichever app you already use.</p>`)}
    <div class="grid grid-cols-2 border-t border-border md:grid-cols-4">
      ${platforms.map((p, i) => `<a href="${p.href}" target="_blank" rel="noopener noreferrer" class="group relative px-6 py-9 transition-colors hover:bg-card md:px-8 ${i % 2 === 0 ? "border-r border-border" : ""} ${i < 2 ? "border-b border-border md:border-b-0" : ""} ${i === 1 ? "md:border-r" : ""}">
        ${icon("ArrowUpRight", "absolute top-6 right-6 size-4 text-muted-foreground transition-colors group-hover:text-primary")}
        <span class="font-mono text-xs text-muted-foreground">0${i + 1}</span>
        <p class="mt-10 font-heading text-2xl">${p.name}</p>
        <p class="mt-1 text-sm text-muted-foreground">${p.what}</p>
      </a>`).join("\n      ")}
    </div>
    <div class="flex flex-col gap-5 border-t border-border px-6 py-8 md:flex-row md:items-center md:justify-between md:px-10">
      <div class="flex gap-4">
        ${icon("Moon", "mt-0.5 size-5 shrink-0 text-primary")}
        <p class="max-w-2xl text-muted-foreground"><span class="font-medium text-foreground">Tonight, try one thing.</span> At 11 PM, put this on, turn your phone face down, and don&rsquo;t touch skip until the first track ends. If your shoulders don&rsquo;t drop, you&rsquo;ve lost four minutes.</p>
      </div>
      <button type="button" class="${BTN.tonightOutline}" data-play data-id="${rituals[1].tracks[0].id}" data-title="${rituals[1].tracks[0].title}" data-artist="${rituals[1].tracks[0].artist}" data-length="${rituals[1].tracks[0].length}">Try it tonight</button>
    </div>`,
  })
}

function chevron() {
  return `<svg class="ml-auto size-4 shrink-0 text-muted-foreground transition-transform details-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>`
}
function accordion(items, tone) {
  return `<div class="border-t border-border">
    ${items.map((f, i) => `<details class="group border-b border-border" ${i === 0 ? "open" : ""}>
      <summary class="flex cursor-pointer list-none items-start justify-between gap-4 py-5 text-base font-medium marker:content-none">${f.q}${chevron()}</summary>
      <div class="pb-5 leading-relaxed ${tone === "ink" ? "text-on-ink-muted" : "text-muted-foreground"}">${f.a}</div>
    </details>`).join("\n    ")}
  </div>`
}

function homeFaq() {
  return section({
    index: "06", label: "Quick answers",
    body: `<div class="grid gap-10 px-6 py-14 md:grid-cols-[1fr_1.4fr] md:px-10 md:py-20">
      ${h2("Before you press play.")}
      ${accordion(faqs)}
    </div>`,
  })
}

function buildHome() {
  const body = [homeHero(), homeStats(), homeBenefits(), homeListeningRoom(), homeHeard(), homeOrigin(), homeEverywhere(), homeFaq(), newsletterBand()].join("\n")
  const extraHead = `<script>window.__RITUALS__ = ${JSON.stringify(rituals)};</script>`
  return layout({ title: "Best Chill & Deep House Vibes | Melodic & Deep House Music", description: "Best Chill & Deep House Vibes is a hand-curated Spotify playlist of chill, deep and melodic house with 24,000+ followers. Press play and listen.", active: "/", body, extraHead, path: "/", ld: schema({ path: "/", faq: faqs }) })
}

// ---------------------------------------------------------------------------
// ABOUT
// ---------------------------------------------------------------------------
function regionOrbit() {
  const regions = [
    { place: "Portugal", note: "Producers on the catalogue", x: 150, y: 30, labelY: 14, anchor: "middle" },
    { place: "West Africa", note: "Producers on the catalogue", x: 253.9, y: 210, labelY: 234, anchor: "middle" },
    { place: "Japan", note: "Producers on the catalogue", x: 46.1, y: 210, labelY: 234, anchor: "middle" },
  ]
  return { regions, svg: `<svg viewBox="0 0 300 300" class="mx-auto h-auto w-full max-w-[340px]" aria-hidden="true">
    <circle cx="150" cy="150" r="120" class="stroke-border" stroke-width="1" stroke-dasharray="3 7" fill="none" />
    ${regions.map((r) => `<line x1="150" y1="150" x2="${r.x}" y2="${r.y}" class="stroke-border" stroke-width="1" />`).join("\n    ")}
    <circle cx="150" cy="150" r="44" class="fill-card stroke-primary" stroke-width="1.5" />
    <text x="150" y="146" text-anchor="middle" class="fill-foreground font-mono text-[10px] tracking-[0.14em] uppercase">Leipzig</text>
    <text x="150" y="160" text-anchor="middle" class="fill-muted-foreground font-mono text-[8px] tracking-[0.1em] uppercase">Est. 1999</text>
    ${regions.map((r) => `<g>
      <circle cx="${r.x}" cy="${r.y}" r="5" class="fill-primary" />
      <circle cx="${r.x}" cy="${r.y}" r="9" class="fill-none stroke-primary/40" stroke-width="1" />
      <text x="${r.x}" y="${r.labelY}" text-anchor="${r.anchor}" class="fill-foreground font-mono text-[10px] tracking-[0.08em] uppercase">${r.place}</text>
    </g>`).join("\n    ")}
  </svg>` }
}

function buildAbout() {
  const timeline = [
    { y: "1999", t: "A market stall in Leipzig", d: "No office, no distributor. A fold-out table, one crate of twelve-inch records and a hand-painted sign at the weekend market." },
    { y: "Then", t: "Two friends, every record argued over", d: "Bryzant and a friend ran the stall, and argued about pretty much every record that went into the crate. It made them really listen before picking anything." },
    { y: "Today", t: "A respected independent label", d: "The stall became a label, and earned its place among the most respected independent names in Central Europe&rsquo;s underground deep house scene." },
  ]
  const { regions, svg: orbitSvg } = regionOrbit()
  const work = [
    { ic: "Disc3", t: "Independent deep house releases", d: "We sign and release deep house and chill house from established and emerging underground artists, selected one track at a time." },
    { ic: "Radio", t: "A hand-picked streaming channel", d: "The playlist gathers chill and deep house selections for focused listening, late nights and slow mornings." },
    { ic: "CalendarDays", t: "Seasonal live events", d: "Every season we take the sound from the record to the club, with deep house nights in Leipzig, Berlin and Hamburg." },
  ]
  const body = [
    section({
      body: `<div class="flex h-11 items-center gap-2 border-b border-border px-6 font-mono text-[11px] tracking-[0.14em] text-muted-foreground uppercase md:px-10">
        <a href="${href("/")}" class="hover:text-foreground">Home</a>
        <span class="opacity-50">/</span>
        <span class="text-foreground">About</span>
      </div>
      <div class="relative flex min-h-[640px] flex-col justify-end overflow-hidden">
        <img src="${ABOUT_HERO_IMAGE}" alt="Best Chill Deep House" class="absolute inset-0 h-full w-full object-cover" />
        <div class="absolute inset-0 bg-gradient-to-t from-ink via-ink/35 to-transparent"></div>
        <div class="relative px-6 py-9 md:px-10 md:py-12">
          ${mono("Independent deep house label &middot; Leipzig &middot; Since 1999", "text-glow")}
          <h1 class="mt-4 max-w-2xl font-heading text-[38px] leading-[1.04] text-balance text-white md:text-[64px]">It started with a crate of records <span class="text-glow">and an argument.</span></h1>
          <p class="mt-5 max-w-xl text-[16px] leading-relaxed text-white/80 md:text-[17px]">Best Chill Deep House is an independent deep house record label from Leipzig, Germany. For more than 25 years we have championed underground deep house and chill house.</p>
          <dl class="mt-8 flex flex-wrap gap-x-10 gap-y-4 border-t border-white/15 pt-6">
            ${stats.map((s) => `<div>
              <dd class="font-heading text-2xl leading-none text-white md:text-[28px]">${s.n}</dd>
              <dt class="mt-1.5 font-mono text-[10px] tracking-[0.14em] text-white/55 uppercase">${s.l}</dt>
            </div>`).join("\n            ")}
          </dl>
        </div>
      </div>`,
    }),
    section({
      index: "01", label: "How it started",
      body: `${sectionIntro("A market stall in Leipzig, 1999.", `<p>Honestly, we&rsquo;re glad they argued. It made us really listen before we picked anything, and that filter never changed.</p>`)}
      <div class="grid gap-12 border-t border-border px-6 py-14 md:grid-cols-[1.1fr_1fr] md:gap-16 md:px-10 md:py-20">
        <ol class="space-y-10 border-l-2 border-border pl-8 md:pl-10">
          ${timeline.map((s) => `<li class="relative">
            <span class="absolute top-1 -left-[41px] size-3 rounded-full border-2 border-background bg-primary md:-left-[49px]"></span>
            ${mono(s.y, "text-primary")}
            <p class="mt-2 text-lg font-medium tracking-tight">${s.t}</p>
            <p class="mt-2 max-w-md text-sm leading-relaxed text-muted-foreground">${s.d}</p>
          </li>`).join("\n          ")}
        </ol>
        <div class="flex md:border-l md:border-border md:pl-16">
          <blockquote class="self-center font-heading text-[30px] leading-[1.18] text-balance md:text-[42px]">Two friends, one crate, <span class="text-primary">zero plan.</span></blockquote>
        </div>
      </div>`,
    }),
    section({
      tone: "ink", index: "02", label: "What we believe",
      body: `<div class="grid gap-10 px-6 py-14 md:grid-cols-[1.2fr_1fr] md:px-10 md:py-20">
        <p class="font-heading text-[30px] leading-[1.15] text-balance md:text-[42px]">Deep house isn&rsquo;t something you put on and forget about. <span class="text-glow">If a track is any good, you can tell someone made it to be listened to.</span></p>
        <div class="space-y-4 self-end text-on-ink-muted md:max-w-md md:justify-self-end">
          <p>You notice the bassline. You notice the quiet bits too, because they&rsquo;re usually setting something up.</p>
          <p class="text-on-ink">So we&rsquo;re picky. A track only joins our catalogue when it has something real to say.</p>
        </div>
      </div>`,
    }),
    section({
      tone: "soft", index: "03", label: "Our artists",
      body: `<div class="grid items-center gap-10 px-6 py-14 md:grid-cols-[1fr_1.1fr] md:px-10 md:py-20">
        <div>
          <h2 class="font-heading text-[34px] leading-[1.08] text-balance md:text-[48px]">An international deep house family.</h2>
          <p class="mt-6 leading-relaxed text-muted-foreground">Our artists live a long way from each other, yet their records have a lot in common: nobody&rsquo;s in a hurry, the mixes have room to breathe and the grooves go on for a while. Where an artist lives has never mattered much to us. How they make music does.</p>
        </div>
        ${orbitSvg}
      </div>
      <div class="flex flex-wrap items-center gap-x-10 gap-y-3 border-t border-border px-6 py-6 md:px-10">
        ${regions.map((r) => `<p class="text-sm text-muted-foreground"><span class="font-medium text-foreground">${r.place}</span> &mdash; ${r.note}</p>`).join("\n        ")}
      </div>`,
    }),
    section({
      index: "04", label: "What we do",
      body: `${sectionIntro("Records, a channel, and a room full of people.", `<p>Three ways the same filter reaches you.</p>`)}
      <div class="grid border-t border-border md:grid-cols-3">
        ${work.map(({ ic, t, d }, i) => `<div class="px-6 py-9 md:px-10 ${i < 2 ? "border-b border-border md:border-r md:border-b-0" : ""}">
          <div class="flex items-center justify-between">
            ${icon(ic, "size-5 text-primary")}
            <span class="font-mono text-xs text-muted-foreground">0${i + 1}</span>
          </div>
          <p class="mt-10 text-lg font-medium tracking-tight">${t}</p>
          <p class="mt-2 text-sm leading-relaxed text-muted-foreground">${d}</p>
        </div>`).join("\n        ")}
      </div>
      <div class="flex flex-col gap-4 border-t border-border px-6 py-8 md:flex-row md:items-center md:justify-between md:px-10">
        ${mono("Hardly anyone finds our music by accident", "text-muted-foreground")}
        <a href="${href("/playlist")}" class="${BTN.aboutListenLink}">Listen to the playlist ${icon("ArrowRight", "")}</a>
      </div>`,
    }),
    section({
      tone: "soft", index: "05", label: "Questions",
      body: `<div class="grid gap-10 px-6 py-14 md:grid-cols-[1fr_1.4fr] md:px-10 md:py-20">
        <h2 class="font-heading text-[34px] leading-[1.08] md:text-[48px]">About the label.</h2>
        ${accordion(aboutFaqs)}
      </div>`,
    }),
    newsletterBand("06", "Hear about releases and events first."),
  ].join("\n")
  return layout({ title: "Best Chill Deep House | Independent Deep House Record Label", description: "Independent deep house record label from Leipzig. Read how it started as a market stall in 1999 and who picks every track on the playlist.", active: "/about", body, path: "/about-us/", ld: schema({ path: "/about-us/", name: "About", crumb: "About", faq: aboutFaqs }) })
}

// ---------------------------------------------------------------------------
// PLAYLIST
// ---------------------------------------------------------------------------
function buildPlaylist() {
  const totalMinutes = Math.round(playlist.reduce((s, t) => { const [m, sec] = t.length.split(":").map(Number); return s + m * 60 + (sec || 0) }, 0) / 60)
  const first = playlist.find((t) => t.id)
  const isOwn = (t) => /INSCT/i.test(t.artist)
  const aside = `<div class="flex h-full flex-col">
    <dl class="grid flex-1 grid-cols-2">
      ${[{ n: String(playlist.length), l: "Tracks" }, { n: `${Math.floor(totalMinutes / 60)}h ${totalMinutes % 60}m`, l: "Running time" }, { n: "24,440", l: "Saves on Spotify" }, { n: "120&ndash;126", l: "BPM, most tracks" }].map((s, i) => `<div class="flex flex-col justify-end px-6 py-7 md:px-8 ${i % 2 === 0 ? "border-r border-border" : ""} ${i < 2 ? "border-b border-border" : ""}">
        <dd class="font-heading text-[30px] leading-none">${s.n}</dd>
        <dt class="mt-2 font-mono text-[11px] tracking-[0.14em] text-muted-foreground uppercase">${s.l}</dt>
      </div>`).join("\n      ")}
    </dl>
  </div>`
  const rows = playlist.map((t, i) => {
    const n = i + 1
    return `<li class="track-row grid grid-cols-[2.5rem_2.25rem_1fr_auto] items-center gap-3 border-b border-ink-2/70 px-4 py-2.5 last:border-b-0 hover:bg-ink-2/50 md:grid-cols-[2.5rem_2.25rem_1.3fr_1fr_8rem_3.5rem] md:px-6" data-title="${t.title.toLowerCase().replace(/"/g, "&quot;")}" data-artist="${t.artist.toLowerCase().replace(/"/g, "&quot;")}" data-own="${isOwn(t)}">
      <span class="font-mono text-xs text-on-ink-muted tabular-nums">${String(n).padStart(3, "0")}</span>
      ${t.id ? playButton({ id: t.id, title: t.title, artist: t.artist, length: t.length }, "ink") : `<a href="${SPOTIFY_PLAYLIST}" target="_blank" rel="noopener noreferrer" aria-label="${t.title} on Spotify" class="grid size-9 place-items-center rounded-lg border border-on-ink/20 text-on-ink-muted hover:text-on-ink">${icon("ArrowUpRight", "size-3.5")}</a>`}
      <span class="min-w-0">
        <span class="flex items-center gap-2 truncate text-on-ink"><span class="truncate">${t.title}</span>${isOwn(t) ? `<span title="INSCT release" class="size-1.5 shrink-0 rounded-full bg-glow"></span>` : ""}</span>
        <span class="block truncate text-sm text-on-ink-muted md:hidden">${t.artist}</span>
      </span>
      <span class="hidden truncate text-sm text-on-ink-muted md:block">${t.artist}</span>
      <span class="hidden font-mono text-xs text-on-ink-muted md:block">${t.added ?? "&mdash;"}</span>
      <span class="text-right font-mono text-xs text-on-ink-muted tabular-nums">${t.length}</span>
    </li>`
  }).join("\n      ")
  const body = [
    pageHero({
      crumb: "Playlist", eyebrow: "Updated weekly &middot; Spotify",
      title: `Best Chill &amp; Deep House <span class="text-primary">Vibes.</span>`,
      body: `<p>Hand-picked chill house, deep house and lounge house, updated every week. For sunsets, driving, studying and the hours when you just want the room to settle.</p>
      <div class="mt-8 flex flex-wrap gap-3">
        <button type="button" class="${BTN.playlistPlay}" data-play data-id="${first.id}" data-title="${first.title}" data-artist="${first.artist}" data-length="${first.length}">${icon("Play", "fill-current")} Play from the top</button>
        <a href="${SPOTIFY_PLAYLIST}" target="_blank" rel="noopener noreferrer" class="${BTN.playlistFollow}">Follow on Spotify ${icon("ArrowUpRight", "")}</a>
      </div>`,
      aside,
    }),
    section({
      tone: "ink", index: "01", label: "Tracklist", aside: `<span id="row-count">${playlist.length} of ${playlist.length}</span>`,
      body: `<div class="px-4 py-8 md:px-10 md:py-12">
        <div class="overflow-hidden rounded-xl border border-ink-2 bg-ink-2/40">
          <div class="flex flex-col gap-3 border-b border-ink-2 p-4 sm:flex-row sm:items-center md:px-6">
            <div class="relative flex-1">
              ${icon("Search", "pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-on-ink-muted")}
              <input id="playlist-search" type="text" placeholder="Search tracks or artists" aria-label="Search tracks or artists" class="h-10 w-full rounded-lg border border-ink-2 bg-ink pl-9 pr-3 text-sm text-on-ink placeholder:text-on-ink-muted outline-none focus-visible:border-glow" />
            </div>
            <div class="flex gap-1 rounded-lg border border-ink-2 bg-ink p-1" role="group" aria-label="Filter">
              <button type="button" data-filter="all" aria-pressed="true" class="playlist-filter rounded-md px-3 py-1.5 text-sm transition-colors bg-primary text-primary-foreground">All tracks</button>
              <button type="button" data-filter="insct" aria-pressed="false" class="playlist-filter rounded-md px-3 py-1.5 text-sm transition-colors text-on-ink-muted hover:text-on-ink">INSCT</button>
            </div>
          </div>
          <div class="grid grid-cols-[2.5rem_2.25rem_1fr_auto] gap-3 border-b border-ink-2 px-4 py-2.5 font-mono text-[11px] tracking-[0.14em] text-on-ink-muted uppercase md:grid-cols-[2.5rem_2.25rem_1.3fr_1fr_8rem_3.5rem] md:px-6">
            <span>#</span><span></span><span>Title</span><span class="hidden md:block">Artist</span><span class="hidden md:block">Added</span><span class="text-right">Time</span>
          </div>
          <ol id="track-list">${rows}</ol>
          <p id="no-match" class="hidden px-6 py-10 text-center text-on-ink-muted">No tracks match your search.</p>
        </div>
        <p class="mt-4 font-mono text-[11px] tracking-[0.14em] uppercase text-on-ink-muted"><span class="mr-1 inline-block size-1.5 rounded-full bg-glow align-middle"></span> = INSCT, Bryzant&rsquo;s own deep house project</p>
      </div>`,
    }),
    newsletterBand("02", "Get the new additions first."),
  ].join("\n")
  return layout({ title: "Deep & Chill House Playlist | Best Chill & Deep House Vibes", description: `Stream the hand-picked deep, chill and melodic house playlist. Browse ${playlist.length} tracks with artists, preview them and follow on Spotify.`, active: "/playlist", body, path: "/playlist/", ld: schema({ path: "/playlist/", crumb: "Playlist" }) })
}

// ---------------------------------------------------------------------------
// BLOG
// ---------------------------------------------------------------------------
function buildBlog() {
  const [lead, ...rest] = blogPosts
  const body = [
    pageHero({
      crumb: "Blog", eyebrow: "Guides &middot; Histories &middot; Comparisons",
      title: `Notes on deep, chill <span class="text-primary">and melodic house.</span>`,
      body: "Where the subgenres came from, how they differ, and what to listen for. Written by Christian Fischer.",
    }),
    section({
      index: "01", label: "Latest",
      body: `<a href="${lead.url}" target="_blank" rel="noopener noreferrer" class="group grid md:grid-cols-[1.25fr_1fr]">
        <div class="overflow-hidden border-b border-border bg-soft md:border-r md:border-b-0">
          <img src="${lead.img}" alt="${lead.title.replace(/"/g, '&quot;')}" loading="lazy" class="aspect-[16/9] h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.02]" />
        </div>
        <div class="flex flex-col px-6 py-9 md:px-10 md:py-12">
          ${mono(`${lead.category} <span class="mx-1.5 opacity-50">/</span> ${lead.date}`, "text-muted-foreground")}
          <h2 class="mt-5 font-heading text-[30px] leading-[1.1] text-balance group-hover:text-primary md:text-[40px]">${lead.title}</h2>
          <p class="mt-4 leading-relaxed text-muted-foreground">${lead.excerpt}</p>
          <div class="mt-auto flex items-center justify-between pt-8">
            <span class="text-sm text-muted-foreground">By ${lead.author}</span>
            <span class="flex items-center gap-1 text-sm font-medium text-primary">Read article ${icon("ArrowUpRight", "")}</span>
          </div>
        </div>
      </a>`,
    }),
    section({
      tone: "soft", index: "02", label: "All articles", aside: `<span>${blogPosts.length} posts</span>`,
      body: `<div class="grid gap-px border-b border-border bg-border sm:grid-cols-2 lg:grid-cols-3">
        ${rest.map((p) => `<a href="${p.url}" target="_blank" rel="noopener noreferrer" class="group flex flex-col bg-soft transition-colors hover:bg-card">
          <div class="overflow-hidden border-b border-border"><img src="${p.img}" alt="${p.title.replace(/"/g, '&quot;')}" loading="lazy" class="aspect-[16/9] w-full object-cover transition-transform duration-500 group-hover:scale-[1.03]" /></div>
          <div class="flex flex-1 flex-col px-6 py-7">
            ${mono(`${p.category} <span class="mx-1.5 opacity-50">/</span> ${p.date}`, "text-muted-foreground")}
            <h3 class="mt-4 text-lg leading-snug font-medium tracking-tight group-hover:text-primary">${p.title}</h3>
            <p class="mt-2 text-sm leading-relaxed text-muted-foreground">${p.excerpt}</p>
            <span class="mt-auto flex items-center gap-1 pt-6 text-sm text-muted-foreground group-hover:text-primary">Read ${icon("ArrowUpRight", "size-3.5")}</span>
          </div>
        </a>`).join("\n        ")}
        ${rest.length % 2 === 1 ? `<div class="hidden bg-soft sm:block lg:hidden"></div>` : ""}
        ${Array.from({ length: (3 - (rest.length % 3)) % 3 }, () => `<div class="hidden bg-soft lg:block"></div>`).join("")}
      </div>
      <div class="flex justify-center px-6 py-8">
        <a href="https://www.bestchilldeephouse.com/blog/" target="_blank" rel="noopener noreferrer" class="${BTN.blogLoadMore}">Load more articles ${icon("ArrowUpRight", "")}</a>
      </div>`,
    }),
    newsletterBand("03", "New articles, quietly, in your inbox."),
  ].join("\n")
  return layout({ title: "Deep House Blog: Guides & Comparisons | Best Chill Deep House", description: "Guides, histories and comparisons across deep house, chill house and melodic house, from the Best Chill Deep House team.", active: "/blog", body, path: "/blog/", ld: schema({ path: "/blog/", crumb: "Blog" }) })
}

// ---------------------------------------------------------------------------
// CONTACT
// ---------------------------------------------------------------------------
function buildContact() {
  const subjects = ["Demo submission", "Booking", "Press", "Something else"]
  const body = [
    pageHero({
      crumb: "Contact", eyebrow: "Leipzig &middot; Germany",
      title: `Get in <span class="text-primary">touch.</span>`,
      body: "Demos, bookings, press, or a track you think belongs on the playlist. Write to us below or by email.",
    }),
    section({
      index: "01", label: "Write to us",
      body: `<div class="grid md:grid-cols-[1.4fr_1fr]">
        <div class="border-b border-border px-6 py-12 md:border-r md:border-b-0 md:px-10 md:py-16">
          <form id="contact-form" class="grid gap-5">
            <div class="form-fields grid gap-5">
              <div class="grid gap-5 sm:grid-cols-2">
                <div class="grid gap-2"><label for="name" class="${LABEL}">Your name</label><input id="name" required autocomplete="name" class="${INPUT}" /></div>
                <div class="grid gap-2"><label for="cemail" class="${LABEL}">Your email</label><input id="cemail" type="email" required autocomplete="email" class="${INPUT}" /></div>
              </div>
              <fieldset class="grid gap-2">
                <legend class="mb-2 text-sm font-medium">Subject</legend>
                <div class="flex flex-wrap gap-2" id="subject-group">
                  ${subjects.map((s, i) => `<button type="button" data-subject="${s}" aria-pressed="${i === 0}" class="subject-btn ${i === 0 ? "rounded-lg border border-primary bg-primary px-3.5 py-2 text-sm text-primary-foreground" : "rounded-lg border border-border bg-card px-3.5 py-2 text-sm text-muted-foreground hover:border-primary hover:text-foreground"}">${s}</button>`).join("\n                  ")}
                </div>
              </fieldset>
              <div class="grid gap-2"><label for="message" class="${LABEL}">Message</label><textarea id="message" required rows="6" placeholder="Tell us about the track and paste a private SoundCloud or Dropbox link." class="${TEXTAREA}"></textarea></div>
              <p class="text-xs text-muted-foreground">We only use your details to reply. <a href="https://www.bestchilldeephouse.com/privacy-policy/" class="underline underline-offset-2">Datenschutzerkl&auml;rung</a></p>
              <div><button type="submit" class="${BTN.contactSend}">Send message</button></div>
            </div>
            <div class="form-done hidden min-h-80 flex-col justify-center gap-3">
              ${icon("Check", "size-7 text-primary")}
              <p class="font-heading text-3xl">Thanks, message sent.</p>
              <p class="text-muted-foreground">We&rsquo;ll reply to the email address you gave us.</p>
            </div>
          </form>
        </div>
        <div class="flex flex-col bg-soft">
          <div class="border-b border-border px-6 py-8 md:px-8">
            ${icon("MapPin", "size-5 text-primary")}
            ${mono("Address", "mt-6 text-muted-foreground")}
            <address class="mt-2 leading-relaxed not-italic">${contact.address.map((l) => `<span class="block">${l}</span>`).join("")}</address>
          </div>
          <div class="border-b border-border px-6 py-8 md:px-8">
            ${icon("Mail", "size-5 text-primary")}
            ${mono("Email", "mt-6 text-muted-foreground")}
            <a href="mailto:${contact.email}" class="mt-2 block font-medium hover:text-primary">${contact.email}</a>
          </div>
          <div class="flex-1 px-6 py-8 md:px-8">
            ${mono("Elsewhere", "text-muted-foreground")}
            <ul class="mt-3 divide-y divide-border border-y border-border">
              ${platforms.map((p) => `<li><a href="${p.href}" target="_blank" rel="noopener noreferrer" class="group flex items-center justify-between py-3 text-sm"><span>${p.name} <span class="text-muted-foreground">&middot; ${p.what}</span></span>${icon("ArrowUpRight", "size-4 text-muted-foreground group-hover:text-primary")}</a></li>`).join("\n              ")}
            </ul>
          </div>
        </div>
      </div>`,
    }),
  ].join("\n")
  return layout({ title: "Contact Best Chill Deep House | Demos, Bookings & Press", description: "Send a demo, booking or press enquiry, or suggest a track for the playlist.", active: "/contact", body, path: "/contact/", robots: "noindex, nofollow", ld: schema({ path: "/contact/", crumb: "Contact" }) })
}

// ---------------------------------------------------------------------------
// write files
// ---------------------------------------------------------------------------
fs.mkdirSync(ASSETS, { recursive: true })
fs.writeFileSync(path.join(OUT, "index.html"), buildHome())
fs.writeFileSync(path.join(OUT, "about.html"), buildAbout())
fs.writeFileSync(path.join(OUT, "playlist.html"), buildPlaylist())
fs.writeFileSync(path.join(OUT, "blog.html"), buildBlog())
fs.writeFileSync(path.join(OUT, "contact.html"), buildContact())

// copy built Tailwind CSS + fonts, rewrite absolute /assets/ urls to relative
const distAssets = path.join(ROOT, "dist/assets")
let css = ""
for (const f of fs.readdirSync(distAssets)) {
  if (f.endsWith(".css")) css += fs.readFileSync(path.join(distAssets, f), "utf8") + "\n"
  else if (f.endsWith(".woff2")) fs.copyFileSync(path.join(distAssets, f), path.join(ASSETS, f))
}
css = css.replace(/url\(\/assets\//g, "url(./")
fs.writeFileSync(path.join(ASSETS, "site.css"), css)
fs.copyFileSync(path.join(__dirname, "site-interactions.js"), path.join(ASSETS, "site.js"))

console.log("Static export written to", OUT)
