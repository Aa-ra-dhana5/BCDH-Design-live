import { Link } from "react-router-dom"
import { ArrowRight, CalendarDays, Disc3, Radio } from "lucide-react"

import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion"
import { Button } from "@/components/ui/button"
import { Mono, NewsletterBand, Section, SectionIntro } from "@/components/site"
import { cn } from "@/lib/utils"
import { ABOUT_HERO_IMAGE, aboutFaqs, stats } from "@/data"

// Copy follows the live /about-us/ page; nothing here is new fact.
const timeline = [
  { y: "1999", t: "A market stall in Leipzig", d: "No office, no distributor. A fold-out table, one crate of twelve-inch records and a hand-painted sign at the weekend market." },
  { y: "Then", t: "Two friends, every record argued over", d: "Bryzant and a friend ran the stall, and argued about pretty much every record that went into the crate. It made them really listen before picking anything." },
  { y: "Today", t: "A respected independent label", d: "The stall became a label, and earned its place among the most respected independent names in Central Europe’s underground deep house scene." },
]

const regions = [
  { place: "Portugal", note: "Producers on the catalogue", x: 150, y: 30, labelY: 14, anchor: "middle" as const },
  { place: "West Africa", note: "Producers on the catalogue", x: 253.9, y: 210, labelY: 234, anchor: "middle" as const },
  { place: "Japan", note: "Producers on the catalogue", x: 46.1, y: 210, labelY: 234, anchor: "middle" as const },
]

const work = [
  { icon: Disc3, t: "Independent deep house releases", d: "We sign and release deep house and chill house from established and emerging underground artists, selected one track at a time." },
  { icon: Radio, t: "A hand-picked streaming channel", d: "The playlist gathers chill and deep house selections for focused listening, late nights and slow mornings." },
  { icon: CalendarDays, t: "Seasonal live events", d: "Every season we take the sound from the record to the club, with deep house nights in Leipzig, Berlin and Hamburg." },
]

function RegionOrbit() {
  return (
    <svg viewBox="0 0 300 300" className="mx-auto h-auto w-full max-w-[340px]" aria-hidden>
      <circle cx="150" cy="150" r="120" className="stroke-border" strokeWidth="1" strokeDasharray="3 7" fill="none" />
      {regions.map((r) => (
        <line key={r.place} x1="150" y1="150" x2={r.x} y2={r.y} className="stroke-border" strokeWidth="1" />
      ))}
      <circle cx="150" cy="150" r="44" className="fill-card stroke-primary" strokeWidth="1.5" />
      <text x="150" y="146" textAnchor="middle" className="fill-foreground font-mono text-[10px] tracking-[0.14em] uppercase">
        Leipzig
      </text>
      <text x="150" y="160" textAnchor="middle" className="fill-muted-foreground font-mono text-[8px] tracking-[0.1em] uppercase">
        Est. 1999
      </text>
      {regions.map((r) => (
        <g key={r.place}>
          <circle cx={r.x} cy={r.y} r="5" className="fill-primary" />
          <circle cx={r.x} cy={r.y} r="9" className="fill-none stroke-primary/40" strokeWidth="1" />
          <text x={r.x} y={r.labelY} textAnchor={r.anchor} className="fill-foreground font-mono text-[10px] tracking-[0.08em] uppercase">
            {r.place}
          </text>
        </g>
      ))}
    </svg>
  )
}

export default function About() {
  return (
    <>
      <Section>
        <div className="flex h-11 items-center gap-2 border-b border-border px-6 font-mono text-[11px] tracking-[0.14em] text-muted-foreground uppercase md:px-10">
          <Link to="/" className="hover:text-foreground">
            Home
          </Link>
          <span className="opacity-50">/</span>
          <span className="text-foreground">About</span>
        </div>
        <div className="relative flex min-h-[640px] flex-col justify-end overflow-hidden">
          <img src={ABOUT_HERO_IMAGE} alt="Best Chill Deep House" className="absolute inset-0 h-full w-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-t from-ink via-ink/35 to-transparent" />
          <div className="relative px-6 py-9 md:px-10 md:py-12">
            <Mono className="text-glow">Independent deep house label · Leipzig · Since 1999</Mono>
            <h1 className="mt-4 max-w-2xl font-heading text-[38px] leading-[1.04] text-balance text-white md:text-[64px]">
              It started with a crate of records <span className="text-glow">and an argument.</span>
            </h1>
            <p className="mt-5 max-w-xl text-[16px] leading-relaxed text-white/80 md:text-[17px]">
              Best Chill Deep House is an independent deep house record label from Leipzig, Germany. For more than 25
              years we have championed underground deep house and chill house.
            </p>
            <dl className="mt-8 flex flex-wrap gap-x-10 gap-y-4 border-t border-white/15 pt-6">
              {stats.map((s) => (
                <div key={s.l}>
                  <dd className="font-heading text-2xl leading-none text-white md:text-[28px]">{s.n}</dd>
                  <dt className="mt-1.5 font-mono text-[10px] tracking-[0.14em] text-white/55 uppercase">{s.l}</dt>
                </div>
              ))}
            </dl>
          </div>
        </div>
      </Section>

      <Section index="01" label="How it started">
        <SectionIntro title="A market stall in Leipzig, 1999.">
          <p>Honestly, we’re glad they argued. It made us really listen before we picked anything, and that filter never changed.</p>
        </SectionIntro>
        <div className="grid gap-12 border-t border-border px-6 py-14 md:grid-cols-[1.1fr_1fr] md:gap-16 md:px-10 md:py-20">
          <ol className="space-y-10 border-l-2 border-border pl-8 md:pl-10">
            {timeline.map((s) => (
              <li key={s.y} className="relative">
                <span className="absolute top-1 -left-[41px] size-3 rounded-full border-2 border-background bg-primary md:-left-[49px]" />
                <Mono className="text-primary">{s.y}</Mono>
                <p className="mt-2 text-lg font-medium tracking-tight">{s.t}</p>
                <p className="mt-2 max-w-md text-sm leading-relaxed text-muted-foreground">{s.d}</p>
              </li>
            ))}
          </ol>
          <div className="flex md:border-l md:border-border md:pl-16">
            <blockquote className="self-center font-heading text-[30px] leading-[1.18] text-balance md:text-[42px]">
              Two friends, one crate, <span className="text-primary">zero plan.</span>
            </blockquote>
          </div>
        </div>
      </Section>

      <Section tone="ink" index="02" label="What we believe">
        <div className="grid gap-10 px-6 py-14 md:grid-cols-[1.2fr_1fr] md:px-10 md:py-20">
          <p className="font-heading text-[30px] leading-[1.15] text-balance md:text-[42px]">
            Deep house isn’t something you put on and forget about. <span className="text-glow">If a track is any good, you can tell someone made it to be listened to.</span>
          </p>
          <div className="space-y-4 self-end text-on-ink-muted md:max-w-md md:justify-self-end">
            <p>You notice the bassline. You notice the quiet bits too, because they’re usually setting something up.</p>
            <p className="text-on-ink">So we’re picky. A track only joins our catalogue when it has something real to say.</p>
          </div>
        </div>
      </Section>

      <Section tone="soft" index="03" label="Our artists">
        <div className="grid items-center gap-10 px-6 py-14 md:grid-cols-[1fr_1.1fr] md:px-10 md:py-20">
          <div>
            <h2 className="font-heading text-[34px] leading-[1.08] text-balance md:text-[48px]">An international deep house family.</h2>
            <p className="mt-6 leading-relaxed text-muted-foreground">
              Our artists live a long way from each other, yet their records have a lot in common: nobody’s in a hurry, the
              mixes have room to breathe and the grooves go on for a while. Where an artist lives has never mattered much to
              us. How they make music does.
            </p>
          </div>
          <RegionOrbit />
        </div>
        <div className="flex flex-wrap items-center gap-x-10 gap-y-3 border-t border-border px-6 py-6 md:px-10">
          {regions.map((r) => (
            <p key={r.place} className="text-sm text-muted-foreground">
              <span className="font-medium text-foreground">{r.place}</span> — {r.note}
            </p>
          ))}
        </div>
      </Section>

      <Section index="04" label="What we do">
        <SectionIntro title="Records, a channel, and a room full of people.">
          <p>Three ways the same filter reaches you.</p>
        </SectionIntro>
        <div className="grid border-t border-border md:grid-cols-3">
          {work.map(({ icon: Icon, t, d }, i) => (
            <div key={t} className={cn("px-6 py-9 md:px-10", i < 2 && "border-b border-border md:border-r md:border-b-0")}>
              <div className="flex items-center justify-between">
                <Icon className="size-5 text-primary" strokeWidth={1.5} />
                <span className="font-mono text-xs text-muted-foreground">0{i + 1}</span>
              </div>
              <p className="mt-10 text-lg font-medium tracking-tight">{t}</p>
              <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{d}</p>
            </div>
          ))}
        </div>
        <div className="flex flex-col gap-4 border-t border-border px-6 py-8 md:flex-row md:items-center md:justify-between md:px-10">
          <Mono className="text-muted-foreground">Hardly anyone finds our music by accident</Mono>
          <Button asChild className="h-10 rounded-lg px-4">
            <Link to="/playlist">
              Listen to the playlist <ArrowRight />
            </Link>
          </Button>
        </div>
      </Section>

      <Section tone="soft" index="05" label="Questions">
        <div className="grid gap-10 px-6 py-14 md:grid-cols-[1fr_1.4fr] md:px-10 md:py-20">
          <h2 className="font-heading text-[34px] leading-[1.08] md:text-[48px]">About the label.</h2>
          <Accordion type="single" collapsible defaultValue="q0" className="border-t border-border">
            {aboutFaqs.map((f, i) => (
              <AccordionItem key={f.q} value={`q${i}`} className="border-border">
                <AccordionTrigger className="py-5 text-base font-medium hover:no-underline">{f.q}</AccordionTrigger>
                <AccordionContent className="pb-5 leading-relaxed text-muted-foreground">{f.a}</AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        </div>
      </Section>

      <NewsletterBand index="06" title="Hear about releases and events first." />
    </>
  )
}
