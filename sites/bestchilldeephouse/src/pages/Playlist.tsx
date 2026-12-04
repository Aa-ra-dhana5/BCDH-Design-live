import { useMemo, useState } from "react"
import { ArrowUpRight, Play, Search } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { ext, Mono, NewsletterBand, PageHero, PlayButton, Section, usePlayer } from "@/components/site"
import { cn } from "@/lib/utils"
import { SPOTIFY_PLAYLIST, type Track } from "@/data"
import playlistJson from "@/playlist.json"

// Full tracklist scraped from the live /playlist/ page (150 tracks, 2026-12-04).
// 33 rows have no Spotify track link on that page; they link to the playlist instead.
type Row = { id: string | null; title: string; artist: string; length: string; added?: string }
const tracks = playlistJson as Row[]

const totalMinutes = Math.round(
  tracks.reduce((s, t) => {
    const [m, sec] = t.length.split(":").map(Number)
    return s + m * 60 + (sec || 0)
  }, 0) / 60,
)
const isOwn = (t: Row) => /INSCT/i.test(t.artist)

export default function Playlist() {
  const { play } = usePlayer()
  const [q, setQ] = useState("")
  const [own, setOwn] = useState(false)
  const rows = useMemo(() => {
    const s = q.trim().toLowerCase()
    return tracks
      .map((t, i) => ({ ...t, n: i + 1 }))
      .filter((t) => (!own || /INSCT/i.test(t.artist)) && (!s || `${t.title} ${t.artist}`.toLowerCase().includes(s)))
  }, [q, own])
  const first = tracks.find((t) => t.id) as Track

  return (
    <>
      <PageHero
        crumb="Playlist"
        eyebrow="Updated weekly · Spotify"
        title={
          <>
            Best Chill & Deep House <span className="text-primary">Vibes.</span>
          </>
        }
        aside={
          <div className="flex h-full flex-col">
            <dl className="grid flex-1 grid-cols-2">
              {[
                { n: String(tracks.length), l: "Tracks" },
                { n: `${Math.floor(totalMinutes / 60)}h ${totalMinutes % 60}m`, l: "Running time" },
                { n: "24,440", l: "Saves on Spotify" },
                { n: "120–126", l: "BPM, most tracks" },
              ].map((s, i) => (
                <div key={s.l} className={cn("flex flex-col justify-end px-6 py-7 md:px-8", i % 2 === 0 && "border-r border-border", i < 2 && "border-b border-border")}>
                  <dd className="font-heading text-[30px] leading-none">{s.n}</dd>
                  <dt className="mt-2 font-mono text-[11px] tracking-[0.14em] text-muted-foreground uppercase">{s.l}</dt>
                </div>
              ))}
            </dl>
          </div>
        }
      >
        <p>
          Hand-picked chill house, deep house and lounge house, updated every week. For sunsets, driving, studying and the
          hours when you just want the room to settle.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Button size="lg" className="h-11 rounded-lg px-5" onClick={() => play(first)}>
            <Play className="fill-current" /> Play from the top
          </Button>
          <Button asChild size="lg" variant="outline" className="h-11 rounded-lg bg-card px-5">
            <a href={SPOTIFY_PLAYLIST} {...ext}>
              Follow on Spotify <ArrowUpRight />
            </a>
          </Button>
        </div>
      </PageHero>

      <Section tone="ink" index="01" label="Tracklist" aside={<span>{rows.length} of {tracks.length}</span>}>
        <div className="px-4 py-8 md:px-10 md:py-12">
          <div className="overflow-hidden rounded-xl border border-ink-2 bg-ink-2/40">
            <div className="flex flex-col gap-3 border-b border-ink-2 p-4 sm:flex-row sm:items-center md:px-6">
              <div className="relative flex-1">
                <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-on-ink-muted" />
                <Input
                  value={q}
                  onChange={(e) => setQ(e.target.value)}
                  placeholder="Search tracks or artists"
                  aria-label="Search tracks or artists"
                  className="h-10 rounded-lg border-ink-2 bg-ink pl-9 text-on-ink placeholder:text-on-ink-muted"
                />
              </div>
              <div className="flex gap-1 rounded-lg border border-ink-2 bg-ink p-1" role="group" aria-label="Filter">
                {[
                  { v: false, l: "All tracks" },
                  { v: true, l: "INSCT" },
                ].map((o) => (
                  <button
                    key={o.l}
                    type="button"
                    aria-pressed={own === o.v}
                    onClick={() => setOwn(o.v)}
                    className={cn("rounded-md px-3 py-1.5 text-sm transition-colors", own === o.v ? "bg-primary text-primary-foreground" : "text-on-ink-muted hover:text-on-ink")}
                  >
                    {o.l}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-[2.5rem_2.25rem_1fr_auto] gap-3 border-b border-ink-2 px-4 py-2.5 font-mono text-[11px] tracking-[0.14em] text-on-ink-muted uppercase md:grid-cols-[2.5rem_2.25rem_1.3fr_1fr_8rem_3.5rem] md:px-6">
              <span>#</span>
              <span />
              <span>Title</span>
              <span className="hidden md:block">Artist</span>
              <span className="hidden md:block">Added</span>
              <span className="text-right">Time</span>
            </div>
            <ol>
              {rows.map((t) => (
                <li key={t.n} className="grid grid-cols-[2.5rem_2.25rem_1fr_auto] items-center gap-3 border-b border-ink-2/70 px-4 py-2.5 last:border-b-0 hover:bg-ink-2/50 md:grid-cols-[2.5rem_2.25rem_1.3fr_1fr_8rem_3.5rem] md:px-6">
                  <span className="font-mono text-xs text-on-ink-muted tabular-nums">{String(t.n).padStart(3, "0")}</span>
                  {t.id ? (
                    <PlayButton track={t as Track} tone="ink" />
                  ) : (
                    <a href={SPOTIFY_PLAYLIST} {...ext} aria-label={`${t.title} on Spotify`} className="grid size-9 place-items-center rounded-lg border border-on-ink/20 text-on-ink-muted hover:text-on-ink">
                      <ArrowUpRight className="size-3.5" />
                    </a>
                  )}
                  <span className="min-w-0">
                    <span className="flex items-center gap-2 truncate text-on-ink">
                      <span className="truncate">{t.title}</span>
                      {isOwn(t) && <span title="INSCT release" className="size-1.5 shrink-0 rounded-full bg-glow" />}
                    </span>
                    <span className="block truncate text-sm text-on-ink-muted md:hidden">{t.artist}</span>
                  </span>
                  <span className="hidden truncate text-sm text-on-ink-muted md:block">{t.artist}</span>
                  <span className="hidden font-mono text-xs text-on-ink-muted md:block">{t.added ?? "—"}</span>
                  <span className="text-right font-mono text-xs text-on-ink-muted tabular-nums">{t.length}</span>
                </li>
              ))}
              {rows.length === 0 && <li className="px-6 py-10 text-center text-on-ink-muted">No tracks match “{q}”.</li>}
            </ol>
          </div>
          <Mono className="mt-4 text-on-ink-muted">
            <span className="mr-1 inline-block size-1.5 rounded-full bg-glow align-middle" /> = INSCT, Bryzant’s own deep house project
          </Mono>
        </div>
      </Section>

      <NewsletterBand index="02" title="Get the new additions first." />
    </>
  )
}
