import { Link } from "react-router-dom"
import { ArrowRight } from "lucide-react"

import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion"
import { Button } from "@/components/ui/button"
import { Mono, NewsletterBand, PageHero, Section, SectionIntro } from "@/components/site"
import { cn } from "@/lib/utils"
import { ABOUT_HERO_IMAGE, aboutFaqs, stats } from "@/data"

// Copy follows the live /about-us/ page; nothing here is new fact.
const timeline = [
  { y: "1999", t: "A market stall in Leipzig", d: "No office, no distributor. A fold-out table, one crate of twelve-inch records and a hand-painted sign at the weekend market." },
  { y: "Then", t: "Two friends, every record argued over", d: "Bryzant and a friend ran the stall, and argued about pretty much every record that went into the crate. It made them really listen before picking anything." },
  { y: "Today", t: "A respected independent label", d: "The stall became a label, and earned its place among the most respected independent names in Central Europe’s underground deep house scene." },
]

const regions = [
  { n: "01", place: "Germany", note: "Where the label began, in Leipzig" },
  { n: "02", place: "Portugal", note: "Producers on the catalogue" },
  { n: "03", place: "West Africa", note: "Producers on the catalogue" },
  { n: "04", place: "Japan", note: "Producers on the catalogue" },
]

const work = [
  { t: "Independent deep house releases", d: "We sign and release deep house and chill house from established and emerging underground artists, selected one track at a time." },
  { t: "A hand-picked streaming channel", d: "The playlist gathers chill and deep house selections for focused listening, late nights and slow mornings." },
  { t: "Seasonal live events", d: "Every season we take the sound from the record to the club, with deep house nights in Leipzig, Berlin and Hamburg." },
]

export default function About() {
  return (
    <>
      <PageHero
        crumb="About"
        eyebrow="Independent deep house label · Leipzig · Since 1999"
        title={
          <>
            It started with a crate of records <span className="text-primary">and an argument.</span>
          </>
        }
        aside={
          <dl className="grid h-full grid-cols-2">
            {stats.map((s, i) => (
              <div key={s.l} className={cn("flex flex-col justify-end px-6 py-8 md:px-8", i % 2 === 0 && "border-r border-border", i < 2 && "border-b border-border")}>
                <dt className="order-2 mt-2 font-mono text-[11px] tracking-[0.14em] text-muted-foreground uppercase">{s.l}</dt>
                <dd className="font-heading text-[34px] leading-none">{s.n}</dd>
              </div>
            ))}
          </dl>
        }
      >
        Best Chill Deep House is an independent deep house record label from Leipzig, Germany. For more than 25 years we
        have championed underground deep house and chill house: releasing records, curating our own streaming channel and
        hosting live events in Leipzig, Berlin and Hamburg.
      </PageHero>

      <Section>
        <img src={ABOUT_HERO_IMAGE} alt="Best Chill Deep House" className="aspect-[16/9] w-full object-cover md:aspect-[21/9]" />
      </Section>

      <Section index="01" label="How it started">
        <SectionIntro title="A market stall in Leipzig, 1999.">
          <p>Honestly, we’re glad they argued. It made us really listen before we picked anything, and that filter never changed.</p>
        </SectionIntro>
        <ol className="grid border-t border-border md:grid-cols-3">
          {timeline.map((s, i) => (
            <li key={s.y} className={cn("px-6 py-9 md:px-10", i < 2 && "border-b border-border md:border-r md:border-b-0")}>
              <p className="font-heading text-[40px] leading-none text-primary">{s.y}</p>
              <p className="mt-6 font-medium">{s.t}</p>
              <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{s.d}</p>
            </li>
          ))}
        </ol>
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
        <SectionIntro title="An international deep house family.">
          <p>
            Our artists live a long way from each other, yet their records have a lot in common: nobody’s in a hurry, the
            mixes have room to breathe and the grooves go on for a while. Where an artist lives has never mattered much to
            us. How they make music does.
          </p>
        </SectionIntro>
        <div className="grid grid-cols-2 border-t border-border md:grid-cols-4">
          {regions.map((r, i) => (
            <div key={r.place} className={cn("px-6 py-9 md:px-8", i % 2 === 0 && "border-r border-border", i < 2 && "border-b border-border md:border-b-0", i === 1 && "md:border-r")}>
              <span className="font-mono text-xs text-muted-foreground">{r.n}</span>
              <p className="mt-10 font-heading text-2xl">{r.place}</p>
              <p className="mt-1 text-sm text-muted-foreground">{r.note}</p>
            </div>
          ))}
        </div>
      </Section>

      <Section index="04" label="What we do">
        <SectionIntro title="Records, a channel, and a room full of people.">
          <p>Three ways the same filter reaches you.</p>
        </SectionIntro>
        <div className="grid border-t border-border md:grid-cols-3">
          {work.map((w, i) => (
            <div key={w.t} className={cn("px-6 py-9 md:px-10", i < 2 && "border-b border-border md:border-r md:border-b-0")}>
              <span className="font-mono text-xs text-muted-foreground">0{i + 1}</span>
              <p className="mt-10 text-lg font-medium tracking-tight">{w.t}</p>
              <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{w.d}</p>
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
