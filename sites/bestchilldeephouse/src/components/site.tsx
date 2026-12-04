/* eslint-disable react-refresh/only-export-components */
import { createContext, useContext, useEffect, useState, type FormEvent, type ReactNode } from "react"
import { Link, NavLink, useLocation } from "react-router-dom"
import { ArrowUpRight, Check, Menu, Pause, Play, X } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { cn } from "@/lib/utils"
import { heroTrack, LOGO_URL, nav, platforms, SHOP_URL, trackUrl, type Track } from "@/data"

export const ext = { target: "_blank", rel: "noopener noreferrer" } as const

/* ---------- Player: one consent-gated Spotify embed shared by every page ---------- */

type PlayerCtx = { current: Track | null; play: (t: Track) => void }
const Player = createContext<PlayerCtx>({ current: null, play: () => {} })
export const usePlayer = () => useContext(Player)

export function PlayerProvider({ children }: { children: ReactNode }) {
  const [current, setCurrent] = useState<Track | null>(null)
  const [consent, setConsent] = useState(() => localStorage.getItem("bcdh-spotify-consent") === "1")
  function giveConsent() {
    localStorage.setItem("bcdh-spotify-consent", "1")
    setConsent(true)
  }
  return (
    <Player.Provider value={{ current, play: setCurrent }}>
      {children}
      {current ? (
        <PlayerBar track={current} consent={consent} onConsent={giveConsent} onClose={() => setCurrent(null)} />
      ) : (
        <MobileListenBar />
      )}
    </Player.Provider>
  )
}

export function PlayButton({ track, className, tone = "light" }: { track: Track; className?: string; tone?: "light" | "ink" }) {
  const { current, play } = usePlayer()
  const active = current?.id === track.id
  return (
    <button
      type="button"
      onClick={() => play(track)}
      aria-label={`Play ${track.title} by ${track.artist}`}
      className={cn(
        "grid size-9 shrink-0 place-items-center rounded-lg border transition-colors",
        active
          ? "border-primary bg-primary text-primary-foreground"
          : tone === "ink"
            ? "border-on-ink/20 text-on-ink hover:border-glow hover:text-glow"
            : "border-border bg-card text-primary hover:border-primary",
        className,
      )}
    >
      {active ? <Pause className="size-3.5 fill-current" /> : <Play className="ml-0.5 size-3.5 fill-current" />}
    </button>
  )
}

// Spotify sets cookies, so the iframe only loads after an explicit click (DSGVO two-click pattern).
function PlayerBar({ track, consent, onConsent, onClose }: { track: Track; consent: boolean; onConsent: () => void; onClose: () => void }) {
  return (
    <div className="fixed inset-x-0 bottom-0 z-50 p-3 md:p-4">
      <div className="mx-auto flex max-w-3xl items-center gap-3 rounded-xl border border-border bg-card p-2 shadow-xl shadow-ink/10">
        {consent ? (
          <iframe
            key={track.id}
            title={`${track.title} on Spotify`}
            src={`https://open.spotify.com/embed/track/${track.id}?utm_source=generator&autoplay=1`}
            className="h-20 min-w-0 flex-1 rounded-lg"
            allow="autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture"
            loading="lazy"
          />
        ) : (
          <div className="flex min-w-0 flex-1 flex-wrap items-center gap-x-4 gap-y-2 px-2 py-1">
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium">
                {track.title} <span className="text-muted-foreground">· {track.artist}</span>
              </p>
              <p className="text-xs text-muted-foreground">
                The player loads from Spotify, which may set cookies.{" "}
                <a href="https://www.bestchilldeephouse.com/privacy-policy/" className="underline underline-offset-2">
                  Privacy
                </a>
              </p>
            </div>
            <div className="flex items-center gap-2">
              <Button size="sm" className="rounded-lg" onClick={onConsent}>
                <Play className="fill-current" /> Load player
              </Button>
              <Button asChild size="sm" variant="ghost" className="rounded-lg">
                <a href={trackUrl(track)} {...ext}>
                  Open in Spotify <ArrowUpRight />
                </a>
              </Button>
            </div>
          </div>
        )}
        <button type="button" onClick={onClose} aria-label="Close player" className="grid size-9 shrink-0 place-items-center rounded-lg text-muted-foreground hover:bg-muted hover:text-foreground">
          <X className="size-4" />
        </button>
      </div>
    </div>
  )
}

function MobileListenBar() {
  const { play } = usePlayer()
  return (
    <div className="fixed inset-x-0 bottom-0 z-40 border-t border-border bg-background/95 p-3 backdrop-blur md:hidden">
      <Button className="h-11 w-full rounded-lg" onClick={() => play(heroTrack)}>
        <Play className="fill-current" /> Listen now, it’s free
      </Button>
    </div>
  )
}

/* ---------- Framed-grid primitives ---------- */

export type Tone = "canvas" | "soft" | "ink" | "primary"
const toneClass: Record<Tone, string> = {
  canvas: "bg-background",
  soft: "bg-soft",
  ink: "bg-ink text-on-ink",
  primary: "bg-primary text-primary-foreground",
}
const railClass: Record<Tone, string> = {
  canvas: "border-border",
  soft: "border-border",
  ink: "border-ink-2",
  primary: "border-white/20",
}

// Every section shares the same 1200px column with hairline rails and corner crosses.
export function Section({ id, tone = "canvas", index, label, aside, children, className }: {
  id?: string; tone?: Tone; index?: string; label?: string; aside?: ReactNode; children: ReactNode; className?: string
}) {
  return (
    <section id={id} className={cn("scroll-mt-14 border-b", railClass[tone], toneClass[tone])}>
      <div className={cn("relative mx-auto max-w-[1200px] border-x", railClass[tone])}>
        <span className="cross -bottom-[6px] -left-[6px] z-10" />
        <span className="cross -right-[6px] -bottom-[6px] z-10" />
        {label && (
          <div className={cn("flex h-11 items-center justify-between border-b px-6 font-mono text-[11px] tracking-[0.14em] uppercase md:px-10", railClass[tone], tone === "ink" ? "text-on-ink-muted" : tone === "primary" ? "text-white/70" : "text-muted-foreground")}>
            <span>
              {index} <span className="mx-1.5 opacity-50">/</span> {label}
            </span>
            {aside}
          </div>
        )}
        <div className={className}>{children}</div>
      </div>
    </section>
  )
}

export function Mono({ children, className }: { children: ReactNode; className?: string }) {
  return <p className={cn("font-mono text-[11px] tracking-[0.14em] uppercase", className)}>{children}</p>
}

export function H2({ children, className }: { children: ReactNode; className?: string }) {
  return <h2 className={cn("font-heading text-[34px] leading-[1.08] text-balance md:text-[48px]", className)}>{children}</h2>
}

/** Two-column section intro: heading left, supporting text right. */
export function SectionIntro({ title, children, tone }: { title: ReactNode; children?: ReactNode; tone?: Tone }) {
  return (
    <div className="grid gap-6 px-6 py-14 md:grid-cols-2 md:px-10 md:py-20">
      <H2>{title}</H2>
      {children && (
        <div className={cn("self-end md:max-w-md md:justify-self-end", tone === "ink" ? "text-on-ink-muted" : "text-muted-foreground")}>{children}</div>
      )}
    </div>
  )
}

/** Inner-page hero: breadcrumb, title, intro, optional aside on the right. */
export function PageHero({ crumb, eyebrow, title, children, aside }: { crumb: string; eyebrow: string; title: ReactNode; children?: ReactNode; aside?: ReactNode }) {
  return (
    <Section>
      <div className="flex h-11 items-center gap-2 border-b border-border px-6 font-mono text-[11px] tracking-[0.14em] text-muted-foreground uppercase md:px-10">
        <Link to="/" className="hover:text-foreground">
          Home
        </Link>
        <span className="opacity-50">/</span>
        <span className="text-foreground">{crumb}</span>
      </div>
      <div className={cn("grid", aside && "md:grid-cols-[1.3fr_1fr]")}>
        <div className={cn("px-6 py-14 md:px-10 md:py-20", aside && "md:border-r md:border-border")}>
          <Mono className="text-primary">{eyebrow}</Mono>
          <h1 className="mt-5 font-heading text-[40px] leading-[1.04] text-balance md:text-[60px]">{title}</h1>
          {children && <div className="mt-6 max-w-xl text-[17px] leading-relaxed text-muted-foreground">{children}</div>}
        </div>
        {aside && <div className="border-t border-border bg-soft md:border-t-0">{aside}</div>}
      </div>
    </Section>
  )
}

export function Rating({ n, tone = "light" }: { n: number; tone?: "light" | "ink" }) {
  return (
    <span className="flex items-center gap-1" aria-label={`Rated ${n} of 5`}>
      {[1, 2, 3, 4, 5].map((i) => (
        <span key={i} className={cn("size-1.5 rounded-[1px]", i <= n ? "bg-primary" : tone === "ink" ? "bg-on-ink/20" : "bg-input")} />
      ))}
    </span>
  )
}

/** The original Best Chill & Deep House Vibes logo, unchanged. */
export function Logo({ className }: { className?: string }) {
  return <img src={LOGO_URL} alt="Best Chill & Deep House Vibes" width={135} height={30} className={cn("h-[30px] w-auto", className)} />
}

/* ---------- Header / Footer ---------- */

export function Header() {
  const { play } = usePlayer()
  const [open, setOpen] = useState(false)
  const { pathname } = useLocation()
  useEffect(() => {
    setOpen(false)
  }, [pathname])
  const linkClass = ({ isActive }: { isActive: boolean }) => cn("transition-colors hover:text-foreground", isActive && "text-foreground")
  return (
    <header className="sticky top-0 z-40 border-b border-border bg-background/90 backdrop-blur-md">
      <div className="relative mx-auto flex h-16 max-w-[1200px] items-center justify-between border-x border-border px-6 md:px-10">
        <Link to="/" aria-label="Best Chill & Deep House Vibes, home">
          <Logo />
        </Link>
        <nav className="hidden items-center gap-8 text-sm text-muted-foreground md:flex">
          {nav.map((n) => (
            <NavLink key={n.to} to={n.to} className={linkClass}>
              {n.label}
            </NavLink>
          ))}
          <a href={SHOP_URL} {...ext} className="flex items-center gap-1 transition-colors hover:text-foreground">
            Shop <ArrowUpRight className="size-3.5" />
          </a>
        </nav>
        <div className="flex items-center gap-2">
          <Button size="sm" className="h-9 rounded-lg px-4" onClick={() => play(heroTrack)}>
            <Play className="fill-current" /> Listen
          </Button>
          <button type="button" className="grid size-9 place-items-center rounded-lg border border-border md:hidden" aria-label="Menu" aria-expanded={open} onClick={() => setOpen(!open)}>
            {open ? <X className="size-4" /> : <Menu className="size-4" />}
          </button>
        </div>
      </div>
      {open && (
        <nav className="border-t border-border bg-background md:hidden">
          {nav.map((n) => (
            <NavLink key={n.to} to={n.to} className={({ isActive }) => cn("block border-b border-border px-6 py-3.5 text-sm", isActive && "text-primary")}>
              {n.label}
            </NavLink>
          ))}
          <a href={SHOP_URL} {...ext} className="block px-6 py-3.5 text-sm">
            Shop ↗
          </a>
        </nav>
      )}
    </header>
  )
}

export function Footer() {
  const listen = [...platforms.map((p) => ({ l: p.name, h: p.href })), { l: "Shop", h: SHOP_URL }]
  return (
    // Light footer so the original (dark-text) logo stays legible.
    <footer className="bg-soft pb-24 md:pb-0">
      <div className="mx-auto grid max-w-[1200px] gap-10 border-x border-border px-6 py-14 md:grid-cols-[1.5fr_1fr_1fr] md:px-10">
        <div>
          <Logo />
          <p className="mt-4 max-w-xs text-sm text-muted-foreground">Independent deep house label from Leipzig. Hand-picked since 1999.</p>
        </div>
        <div>
          <Mono className="text-muted-foreground">Listen</Mono>
          <ul className="mt-4 space-y-2 text-sm">
            {listen.map((p) => (
              <li key={p.l}>
                <a href={p.h} {...ext} className="hover:text-primary">
                  {p.l}
                </a>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <Mono className="text-muted-foreground">Label</Mono>
          <ul className="mt-4 space-y-2 text-sm">
            {nav.map((n) => (
              <li key={n.to}>
                <Link to={n.to} className="hover:text-primary">
                  {n.label}
                </Link>
              </li>
            ))}
            <li>
              <a href="https://www.bestchilldeephouse.com/impressum/" className="hover:text-primary">
                Impressum
              </a>
            </li>
            <li>
              <a href="https://www.bestchilldeephouse.com/privacy-policy/" className="hover:text-primary">
                Datenschutzerklärung
              </a>
            </li>
          </ul>
        </div>
      </div>
      <div className="border-t border-border">
        <p className="mx-auto max-w-[1200px] border-x border-border px-6 py-4 font-mono text-[11px] tracking-[0.14em] text-muted-foreground uppercase md:px-10">
          © Best Chill Deep House · Leipzig · Since 1999
        </p>
      </div>
    </footer>
  )
}

/* ---------- Newsletter band (used on several pages) ---------- */

export function NewsletterBand({ index = "07", title = "Reclaim your focus. And your evenings." }: { index?: string; title?: string }) {
  const { play } = usePlayer()
  const [email, setEmail] = useState("")
  const [consent, setConsent] = useState(false)
  const [done, setDone] = useState(false)

  // Prototype only. On WordPress this posts to admin-ajax.php
  // (action: bryzant_newsletter_subscribe) from the bryzant-connector plugin.
  function submit(e: FormEvent) {
    e.preventDefault()
    if (email && consent) setDone(true)
  }

  return (
    <Section id="newsletter" tone="primary" index={index} label="The list">
      <div className="grid gap-12 px-6 py-14 md:grid-cols-2 md:px-10 md:py-20">
        <div>
          <H2>{title}</H2>
          <p className="mt-6 max-w-md leading-relaxed text-white/80">
            New hand-picked tracks, mixes and seasonal event dates, sent quietly and only when something genuinely worth
            hearing lands.
          </p>
          <Button size="lg" className="mt-8 h-11 rounded-lg bg-white px-5 text-primary hover:bg-white/90" onClick={() => play(heroTrack)}>
            <Play className="fill-current" /> Press play now
          </Button>
        </div>

        {done ? (
          <div className="flex flex-col justify-center gap-3 self-center">
            <Check className="size-7" />
            <p className="font-heading text-2xl">You’re on the list.</p>
            <p className="text-white/80">Check your inbox to confirm. Then go press play.</p>
          </div>
        ) : (
          <form onSubmit={submit} className="flex flex-col gap-4 self-center rounded-xl bg-white/10 p-6 ring-1 ring-white/20">
            <Label htmlFor="email" className="font-medium">
              Let the good ones come to you
            </Label>
            <Input
              id="email"
              type="email"
              required
              placeholder="Enter your email address"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="h-11 rounded-lg border-0 bg-white text-foreground"
            />
            <div className="flex items-start gap-3">
              <Checkbox id="consent" checked={consent} onCheckedChange={(v) => setConsent(v === true)} className="mt-0.5 border-white/70 data-[state=checked]:bg-white data-[state=checked]:text-primary" />
              <Label htmlFor="consent" className="text-sm leading-snug font-normal text-white/85">
                I agree to receive occasional emails and can unsubscribe anytime.
              </Label>
            </div>
            <Button type="submit" size="lg" className="h-11 rounded-lg bg-ink text-on-ink hover:bg-ink-2 disabled:opacity-60" disabled={!consent}>
              Send me the music
            </Button>
            <p className="text-center text-xs text-white/70">Occasional drops only. Zero spam. Unsubscribe in one click.</p>
          </form>
        )}
      </div>
    </Section>
  )
}
