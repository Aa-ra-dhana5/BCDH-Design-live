import { useState } from "react"
import { ArrowUpRight, Headphones, Moon, Play, SkipForward, Sparkles } from "lucide-react"

import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion"
import { Button } from "@/components/ui/button"
import { ext, H2, Mono, NewsletterBand, PlayButton, Rating, Section, usePlayer } from "@/components/site"
import { cn } from "@/lib/utils"
import { faqs, feedback, heroTrack, ownTracks, platforms, rituals, SPOTIFY_PLAYLIST, stats, supporters, type Feedback } from "@/data"

/* ---------- Line-art turntable (replaces stock photography) ---------- */

function Turntable() {
  const grooves = Array.from({ length: 10 }, (_, i) => 108 - i * 7)
  return (
    <svg viewBox="0 0 420 330" className="h-auto w-full max-w-[440px]" fill="none" aria-hidden>
      <rect x="10" y="10" width="400" height="310" rx="14" className="stroke-foreground/25" strokeWidth="1.25" />
      <rect x="22" y="22" width="376" height="286" rx="9" className="stroke-foreground/10" />
      <circle cx="176" cy="165" r="128" className="stroke-foreground/30" strokeWidth="1.25" />
      <g className="spin-slow">
        <circle cx="176" cy="165" r="118" className="stroke-foreground/45" strokeWidth="1.25" />
        {grooves.map((r) => (
          <circle key={r} cx="176" cy="165" r={r} stroke="var(--glow)" strokeOpacity={0.35 + (108 - r) / 220} strokeWidth="0.9" />
        ))}
        <circle cx="176" cy="165" r="34" fill="var(--accent)" stroke="var(--glow)" strokeWidth="1.25" />
        <path d="M176 140 a25 25 0 0 1 22 13" stroke="var(--primary)" strokeWidth="1.25" strokeLinecap="round" />
      </g>
      <circle cx="176" cy="165" r="3.5" className="fill-foreground/60" />
      {/* tonearm */}
      <circle cx="352" cy="62" r="18" className="stroke-foreground/40" strokeWidth="1.25" />
      <circle cx="352" cy="62" r="6" className="stroke-foreground/40" strokeWidth="1.25" />
      <path d="M352 62 L340 218 L282 254" className="stroke-foreground/60" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      <rect x="266" y="248" width="26" height="12" rx="2" transform="rotate(-30 279 254)" className="stroke-foreground/60" strokeWidth="1.5" />
      {/* controls */}
      <circle cx="352" cy="280" r="10" className="stroke-foreground/30" strokeWidth="1.25" />
      <circle cx="320" cy="280" r="10" className="stroke-foreground/30" strokeWidth="1.25" />
      <text x="40" y="298" className="fill-foreground/40 font-mono text-[10px] tracking-widest">33⅓ RPM</text>
    </svg>
  )
}

function Hero() {
  const { play, current } = usePlayer()
  const t = current ?? heroTrack
  return (
    <Section id="top">
      <div className="grid md:grid-cols-[1.15fr_1fr]">
        <div className="px-6 py-16 md:border-r md:border-border md:px-10 md:py-24">
          <Mono className="text-primary">Independent deep house label · Leipzig · Est. 1999</Mono>
          <h1 className="mt-6 font-heading text-[44px] leading-[1.02] text-balance md:text-[68px]">
            Close the forty tabs <span className="text-primary">in your head.</span>
          </h1>
          <p className="mt-7 max-w-lg text-[17px] leading-relaxed text-muted-foreground">
            Stop burning fifteen minutes skipping through sterile lo-fi to find one good track. Warm, slow-burning deep
            and melodic house, hand-picked by a real DJ, so your shoulders drop and your evenings feel like yours again.
          </p>
          <div className="mt-9 flex flex-wrap gap-3">
            <Button size="lg" className="h-11 rounded-lg px-5" onClick={() => play(heroTrack)}>
              <Play className="fill-current" /> Play “{heroTrack.title}”
            </Button>
            <Button asChild size="lg" variant="outline" className="h-11 rounded-lg bg-card px-5">
              <a href={SPOTIFY_PLAYLIST} {...ext}>
                Listen free on Spotify <ArrowUpRight />
              </a>
            </Button>
          </div>
          <p className="mt-4 text-sm text-muted-foreground">Free on Spotify, YouTube and SoundCloud. Nothing to sign up for.</p>
        </div>

        <div className="flex flex-col border-t border-border bg-soft md:border-t-0">
          <div className="grid flex-1 place-items-center px-8 py-10">
            <Turntable />
          </div>
          <div className="flex items-center gap-4 border-t border-border bg-card px-6 py-4 md:px-8">
            <PlayButton track={t} />
            <div className="min-w-0 flex-1">
              <Mono className="text-muted-foreground">{current ? "Now playing" : "Start here"}</Mono>
              <p className="mt-0.5 truncate font-medium">
                {t.title} <span className="font-normal text-muted-foreground">· {t.artist}</span>
              </p>
            </div>
            <span className="font-mono text-xs text-muted-foreground tabular-nums">{t.length}</span>
          </div>
        </div>
      </div>

      {/* Support strip: names exactly as Inflyte reports print them under "Support from" */}
      <div className="grid grid-cols-2 border-t border-border md:grid-cols-[auto_repeat(4,1fr)_1.4fr]">
        <div className="col-span-2 flex items-center border-b border-border px-6 py-4 md:col-span-1 md:border-r md:border-b-0 md:px-10">
          <Mono className="text-muted-foreground">INSCT support from</Mono>
        </div>
        {supporters.map((s, i) => (
          <div key={s} className={cn("flex items-center px-6 py-4 text-[15px] font-medium md:border-r md:border-border", i % 2 === 0 && "border-r border-border", i < 2 && "border-b border-border md:border-b-0")}>
            {s}
          </div>
        ))}
        <div className="col-span-2 flex items-center gap-2 border-t border-border px-6 py-4 text-[15px] md:col-span-1 md:border-t-0">
          <span className="size-1.5 rounded-full bg-glow" />
          <span className="font-medium">In rotation on Pure FM Berlin</span>
        </div>
      </div>
    </Section>
  )
}

function Stats() {
  return (
    <Section tone="soft">
      <div className="grid grid-cols-2 md:grid-cols-4">
        {stats.map((s, i) => (
          <div key={s.l} className={cn("px-6 py-9 md:px-10", i % 2 === 0 && "border-r border-border", i < 2 && "border-b border-border md:border-b-0", i === 1 && "md:border-r")}>
            <p className="font-heading text-[40px] leading-none text-foreground">{s.n}</p>
            <Mono className="mt-3 text-muted-foreground">{s.l}</Mono>
          </div>
        ))}
      </div>
    </Section>
  )
}

const benefits = [
  { icon: SkipForward, t: "End the skip spiral", d: "Press play once and leave your phone alone. Long, smooth transitions mean nothing yanks you out of the zone." },
  { icon: Headphones, t: "Three hours, unbroken", d: "Warm, hypnotic basslines hold the room steady while you design, write or build, without ear fatigue." },
  { icon: Sparkles, t: "100% human taste", d: "Algorithms optimise for average. Every track is chosen by Bryzant, who has been digging since 1999." },
  { icon: Moon, t: "Your evenings, back", d: "Shift from high-alert work mode into golden-hour cooking, late drives, and nights that feel like yours." },
]

function Benefits() {
  return (
    <Section index="01" label="What changes">
      <div className="grid gap-6 px-6 py-14 md:grid-cols-2 md:px-10 md:py-20">
        <H2>What changes when you stop skipping.</H2>
        <p className="self-end text-muted-foreground md:max-w-md md:justify-self-end">
          Built for people who notice the lighting in a room, the warmth of a bassline, and the exact second a bad
          transition breaks their focus.
        </p>
      </div>
      <div className="grid border-t border-border sm:grid-cols-2 lg:grid-cols-4">
        {benefits.map(({ icon: Icon, t, d }, i) => (
          <div key={t} className={cn("border-border px-6 py-9 md:px-8", i < 3 && "border-b lg:border-b-0", i % 2 === 0 && "sm:border-r", i === 1 && "lg:border-r", i === 2 && "sm:border-b-0")}>
            <div className="flex items-center justify-between">
              <Icon className="size-5 text-primary" strokeWidth={1.5} />
              <span className="font-mono text-xs text-muted-foreground">0{i + 1}</span>
            </div>
            <p className="mt-10 text-lg font-medium tracking-tight">{t}</p>
            <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{d}</p>
          </div>
        ))}
      </div>
    </Section>
  )
}

function ListeningRoom() {
  const [key, setKey] = useState(rituals[0].key)
  const r = rituals.find((x) => x.key === key)!
  return (
    <Section id="listen" tone="ink" index="02" label="The listening room" aside={<span className="hidden sm:inline">Hand-picked · Spotify</span>}>
      <div className="px-6 py-14 md:px-10 md:py-20">
        <div className="grid gap-6 md:grid-cols-2">
          <H2>Test-drive your next headspace.</H2>
          <p className="self-end text-on-ink-muted md:max-w-md md:justify-self-end">
            Don’t take our word for it. Pick your moment, hit play, and notice the difference in the first fifteen seconds.
          </p>
        </div>

        {/* Real player chrome, not a stock mockup */}
        <div className="mt-12 overflow-hidden rounded-xl border border-ink-2 bg-ink-2/40">
          <div className="grid md:grid-cols-[240px_1fr]">
            <div className="flex border-b border-ink-2 md:flex-col md:border-r md:border-b-0" role="tablist">
              {rituals.map((x) => (
                <button
                  key={x.key}
                  role="tab"
                  aria-selected={x.key === key}
                  onClick={() => setKey(x.key)}
                  className={cn(
                    "relative flex-1 px-4 py-3.5 text-left text-sm transition-colors md:flex-none md:px-5 md:py-4",
                    x.key === key ? "bg-ink-2 text-on-ink" : "text-on-ink-muted hover:text-on-ink",
                  )}
                >
                  {x.key === key && <span className="absolute inset-x-0 bottom-0 h-0.5 bg-glow md:inset-y-0 md:right-auto md:h-auto md:w-0.5" />}
                  <span className="font-medium">{x.label}</span>
                  <span className="mt-0.5 hidden font-mono text-[11px] text-on-ink-muted md:block">{x.tracks.length} tracks</span>
                </button>
              ))}
            </div>
            <div role="tabpanel">
              <p className="border-b border-ink-2 px-5 py-4 text-on-ink md:px-6">{r.when}</p>
              <div className="grid grid-cols-[2.5rem_1fr_auto] gap-4 border-b border-ink-2 px-5 py-2.5 font-mono text-[11px] tracking-[0.14em] text-on-ink-muted uppercase md:grid-cols-[2.5rem_1.2fr_1fr_auto] md:px-6">
                <span>#</span>
                <span>Title</span>
                <span className="hidden md:block">Artist</span>
                <span>Time</span>
              </div>
              <ul>
                {r.tracks.map((t, i) => (
                  <li key={t.id} className="grid grid-cols-[2.5rem_1fr_auto] items-center gap-4 border-b border-ink-2/70 px-5 py-3 last:border-b-0 hover:bg-ink-2/50 md:grid-cols-[2.5rem_1.2fr_1fr_auto] md:px-6">
                    <PlayButton track={t} tone="ink" />
                    <span className="min-w-0">
                      <span className="block truncate text-on-ink">{t.title}</span>
                      <span className="block truncate text-sm text-on-ink-muted md:hidden">{t.artist}</span>
                    </span>
                    <span className="hidden truncate text-sm text-on-ink-muted md:block">{t.artist}</span>
                    <span className="font-mono text-xs text-on-ink-muted tabular-nums">{t.length}</span>
                    <span className="sr-only">{i + 1}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </div>
    </Section>
  )
}

function FeedbackCard({ f }: { f: Feedback }) {
  return (
    <figure className="flex h-full flex-col rounded-xl border border-border bg-card p-6">
      <div className="flex items-center justify-between">
        <Mono className="text-muted-foreground">{f.source === "YouTube" ? "Listener" : "DJ & radio feedback"}</Mono>
        {f.rating && <Rating n={f.rating} />}
      </div>
      <blockquote className="mt-5 flex-1 text-[17px] leading-snug tracking-tight">“{f.quote}”</blockquote>
      <figcaption className="mt-6 border-t border-border pt-4">
        <p className="text-sm font-medium">
          {f.who}
          {f.where && <span className="font-normal text-muted-foreground"> · {f.where}</span>}
        </p>
        <p className="mt-1 truncate font-mono text-[11px] text-muted-foreground">{f.track}</p>
      </figcaption>
    </figure>
  )
}

function Heard() {
  return (
    <Section tone="soft" index="03" label="Heard by the right people">
      <div className="grid md:grid-cols-[1fr_1.55fr]">
        <div className="border-b border-border px-6 py-14 md:border-r md:border-b-0 md:px-10 md:py-20">
          <div className="md:sticky md:top-24">
            <H2>
              We make some of it. <span className="text-primary">The DJs noticed.</span>
            </H2>
            <p className="mt-6 leading-relaxed text-muted-foreground">
              INSCT is Bryzant’s own deep house project. Its releases sit on the playlist next to the artists we rate, and
              go out to DJs and radio stations across Europe before release day.
            </p>
            <ul className="mt-8 divide-y divide-border border-y border-border">
              {ownTracks.map((t) => (
                <li key={t.id} className="flex items-center gap-4 py-3">
                  <PlayButton track={t} />
                  <div className="min-w-0 flex-1">
                    <p className="truncate">{t.title}</p>
                    <p className="truncate text-sm text-muted-foreground">{t.artist}</p>
                  </div>
                  <span className="font-mono text-xs text-muted-foreground tabular-nums">{t.length}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
        <div className="px-6 py-14 md:px-10 md:py-20">
          <div className="grid gap-4 sm:grid-cols-2">
            {feedback.map((f) => (
              <FeedbackCard key={f.who + f.track} f={f} />
            ))}
          </div>
          <p className="mt-6 text-xs leading-relaxed text-muted-foreground">
            DJ and radio comments from Inflyte promo campaigns for INSCT releases, 2025–2026, quoted as written.
            “Support from” means the DJ or their team rated or downloaded the promo.
          </p>
        </div>
      </div>
    </Section>
  )
}

function Origin() {
  const steps = [
    { y: "1999", t: "A fold-out table at the Leipzig weekend market", d: "One crate of twelve-inches, a hand-painted sign, and two friends, Bryzant one of them, arguing about every record that went in." },
    { y: "Then", t: "The stall became a label", d: "And earned its place among the most respected independent names in Central Europe’s underground deep house scene." },
    { y: "Today", t: "Same filter, every track", d: "Releases from Germany, Portugal, West Africa and Japan, seasonal nights in Leipzig, Berlin and Hamburg, and a playlist picked by hand." },
  ]
  return (
    <Section index="04" label="Since 1999">
      <div className="grid gap-8 px-6 py-14 md:grid-cols-2 md:px-10 md:py-20">
        <H2>
          Algorithms optimise for average. <span className="text-primary">Humans curate for soul.</span>
        </H2>
        <div className="self-end md:max-w-md md:justify-self-end">
          <p className="leading-relaxed text-muted-foreground">
            No office, no distributor. Just two friends who couldn’t agree on which records deserved a place in the crate.
            More than 25 years later, Bryzant still uses the same filter.
          </p>
          <p className="mt-6 border-l-2 border-primary pl-4 text-lg font-medium tracking-tight">
            If it doesn’t make your shoulders drop and your pulse slow down, it doesn’t make the cut.
          </p>
        </div>
      </div>
      <ol className="grid border-t border-border md:grid-cols-3">
        {steps.map((s, i) => (
          <li key={s.y} className={cn("px-6 py-9 md:px-10", i < 2 && "border-b border-border md:border-r md:border-b-0")}>
            <p className="font-heading text-[40px] leading-none text-primary">{s.y}</p>
            <p className="mt-6 font-medium">{s.t}</p>
            <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{s.d}</p>
          </li>
        ))}
      </ol>
    </Section>
  )
}

function Everywhere() {
  return (
    <Section tone="soft" index="05" label="Listen everywhere">
      <div className="grid gap-6 px-6 py-14 md:grid-cols-2 md:px-10 md:py-20">
        <H2>Tired of digging through noise for one real track?</H2>
        <p className="self-end text-muted-foreground md:max-w-md md:justify-self-end">
          Join the 24,000+ people who saved the playlist, and bring the same warmth to whichever app you already use.
        </p>
      </div>
      <div className="grid grid-cols-2 border-t border-border md:grid-cols-4">
        {platforms.map((p, i) => (
          <a
            key={p.name}
            href={p.href}
            {...ext}
            className={cn("group relative px-6 py-9 transition-colors hover:bg-card md:px-8", i % 2 === 0 && "border-r border-border", i < 2 && "border-b border-border md:border-b-0", i === 1 && "md:border-r")}
          >
            <ArrowUpRight className="absolute top-6 right-6 size-4 text-muted-foreground transition-colors group-hover:text-primary" />
            <span className="font-mono text-xs text-muted-foreground">0{i + 1}</span>
            <p className="mt-10 font-heading text-2xl">{p.name}</p>
            <p className="mt-1 text-sm text-muted-foreground">{p.what}</p>
          </a>
        ))}
      </div>
      {/* Honest urgency: a reason to act tonight, no countdowns or invented scarcity */}
      <div className="flex flex-col gap-5 border-t border-border px-6 py-8 md:flex-row md:items-center md:justify-between md:px-10">
        <div className="flex gap-4">
          <Moon className="mt-0.5 size-5 shrink-0 text-primary" strokeWidth={1.5} />
          <p className="max-w-2xl text-muted-foreground">
            <span className="font-medium text-foreground">Tonight, try one thing.</span> At 11 PM, put this on, turn your
            phone face down, and don’t touch skip until the first track ends. If your shoulders don’t drop, you’ve lost four
            minutes.
          </p>
        </div>
        <TonightButton />
      </div>
    </Section>
  )
}

function TonightButton() {
  const { play } = usePlayer()
  return (
    <Button variant="outline" className="h-10 shrink-0 rounded-lg bg-card px-4" onClick={() => play(rituals[1].tracks[0])}>
      Try it tonight
    </Button>
  )
}

function Faq() {
  return (
    <Section index="06" label="Quick answers">
      <div className="grid gap-10 px-6 py-14 md:grid-cols-[1fr_1.4fr] md:px-10 md:py-20">
        <H2>Before you press play.</H2>
        <Accordion type="single" collapsible defaultValue="q0" className="border-t border-border">
          {faqs.map((f, i) => (
            <AccordionItem key={f.q} value={`q${i}`} className="border-border">
              <AccordionTrigger className="py-5 text-base font-medium hover:no-underline">{f.q}</AccordionTrigger>
              <AccordionContent className="pb-5 leading-relaxed text-muted-foreground">{f.a}</AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>
      </div>
    </Section>
  )
}

export default function Home() {
  return (
    <>
      <Hero />
      <Stats />
      <Benefits />
      <ListeningRoom />
      <Heard />
      <Origin />
      <Everywhere />
      <Faq />
      <NewsletterBand />
    </>
  )
}
