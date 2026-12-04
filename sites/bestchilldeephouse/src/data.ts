// Content for the merged homepage. Every track below is on the live
// "Best Chill & Deep House Vibes" playlist (checked 2026-12-03); Spotify IDs
// come from that page. Do not add tracks that aren't on the playlist.

export const SPOTIFY_PLAYLIST_ID = "026Akmk8xEivwrMzBvCwtI"
export const SPOTIFY_PLAYLIST = `https://open.spotify.com/playlist/${SPOTIFY_PLAYLIST_ID}`
export const YOUTUBE = "https://www.youtube.com/playlist?list=PLYoF3Ukjzpwfq7T1TslHBTkALFA3jWAep"
export const SOUNDCLOUD = "https://soundcloud.com/bryzant"
export const SHOP_URL = "https://23038.myspreadshop.de/"

// Original logo, served from the live site (bundle it into the theme on WordPress).
export const LOGO_URL = "https://www.bestchilldeephouse.com/wp-content/uploads/2026/04/Chill-Deep-House-Vibes-Logo-1.png"

// Original About page hero image, from the live /about-us/ page.
export const ABOUT_HERO_IMAGE = "https://www.bestchilldeephouse.com/wp-content/uploads/2026/04/Frame-88-1.png"

export const nav = [
  { label: "About", to: "/about" },
  { label: "Playlist", to: "/playlist" },
  { label: "Blog", to: "/blog" },
  { label: "Contact", to: "/contact" },
]

export type Track = { id: string; title: string; artist: string; length: string }
export const trackUrl = (t: Track) => `https://open.spotify.com/track/${t.id}`

export const heroTrack: Track = { id: "7aFS9hifCatwcoKTyGPJa1", title: "Furnace Creek", artist: "Tim Green", length: "3:42" }

export const rituals: { key: string; label: string; when: string; tracks: Track[] }[] = [
  {
    key: "work",
    label: "Deep Work",
    when: "For 2 PM sprints when you need zero distraction.",
    tracks: [
      heroTrack,
      { id: "5DoK7FVSLoLbRKsViwARSM", title: "Bungalow", artist: "INSCT", length: "6:21" },
      { id: "5WiXpDu1pBRjgkOBl0rlD4", title: "Stairway", artist: "Guy Mantzur, Yuvèe", length: "6:48" },
    ],
  },
  {
    key: "golden",
    label: "Golden Hour",
    when: "For closing the laptop, dimming the lamps, and exhaling.",
    tracks: [
      { id: "0ZmWaFfrQUDVYpAE7iHujh", title: "another lifetime", artist: "kalm", length: "3:35" },
      { id: "0ytDnkYrIbFCVu7kyE1XRV", title: "Sundown", artist: "H:dn", length: "2:58" },
      { id: "29WDbn8QnTxuaXCLB881SO", title: "Aegean Dust", artist: "Birds of Mind", length: "5:05" },
    ],
  },
  {
    key: "drive",
    label: "Late-Night Drive",
    when: "For cracked windows, empty roads, and a clear head.",
    tracks: [
      { id: "1Pejl9VVAC6WBqLFTVb9rS", title: "Only I Know What You Said", artist: "Nick Warren", length: "7:37" },
      { id: "2gSa6ONTEXdtm598yJaHBn", title: "Caprice", artist: "Sébastien Léger, Lost Miracle", length: "8:09" },
      { id: "4dGI47PyZaGUlIdfgB7qVv", title: "Midnight Tides", artist: "Maone", length: "2:45" },
    ],
  },
]

// INSCT (Bryzant's deep house project) tracks on the playlist.
export const ownTracks: Track[] = [
  { id: "60MlGwP1aeLiBgYbzvSdgb", title: "Silence Of The Night", artist: "Roxy Tones, INSCT", length: "2:58" },
  { id: "6bJ6dLUTwsihzFh6Sl61xy", title: "Medicine", artist: "INSCT, Jules", length: "3:36" },
]

export const playlistArtists = ["Adriatique", "Lane 8", "Nick Warren", "Monolink", "kalm", "Sébastien Léger", "MoBlack", "Guy Mantzur", "Tim Green", "Stavroz"]

export const platforms = [
  { name: "Spotify", what: "The hand-picked playlist", href: SPOTIFY_PLAYLIST },
  { name: "YouTube", what: "Long-form mixes", href: YOUTUBE },
  { name: "SoundCloud", what: "Bryzant's own sets", href: SOUNDCLOUD },
  { name: "Instagram", what: "Daily moods", href: "https://www.instagram.com/bestchillanddeephousevibes" },
]

export const faqs = [
  {
    q: "How is this different from Spotify's “Deep Focus” or lo-fi channels?",
    a: "Those are assembled by algorithms to fill hours of background. This playlist is picked by one person, DJ and producer Bryzant, for warmth, depth and flow. Some of it comes from his own deep house project, INSCT, which DJs and radio stations across Europe already support.",
  },
  {
    q: "Does it cost anything?",
    a: "No. The playlist is free on Spotify, full mixes are free on YouTube, and Bryzant's sets are free on SoundCloud. Use whichever app you already have open.",
  },
  {
    q: "Is any of this AI-generated?",
    a: "No. Every track is made by real artists and chosen by ear. No generated filler to pad out the runtime.",
  },
  {
    q: "What does it actually sound like?",
    a: "Chill, deep and melodic house: warm basslines, unhurried grooves, long transitions. Nothing designed to jolt you out of the zone.",
  },
  {
    q: "Who is behind this?",
    a: "An independent deep house label from Leipzig. It began in 1999 as a record stall at the weekend market, run by two friends. One of them, DJ and producer Bryzant, still picks every track on the playlist by hand.",
  },
  {
    q: "Can I hear it live?",
    a: "Yes. Every season we host deep house nights in Leipzig, Berlin and Hamburg. Join the newsletter to hear about dates first.",
  },
  {
    q: "Will the newsletter flood my inbox?",
    a: "Never. We only write when something genuinely worth hearing lands, and every email has a one-click unsubscribe.",
  },
]

// ---- Verified numbers (checked 2026-12-03/04) ----
export const stats = [
  { n: "24,440", l: "Spotify saves", src: "open.spotify.com playlist page" },
  { n: "32.6K", l: "YouTube subscribers", src: "@BestChillandDeepHouseVibes" },
  { n: "541K", l: "views on “I’ll find my way”", src: "YouTube" },
  { n: "1999", l: "first record stall, Leipzig", src: "About page" },
]

// ---- INSCT feedback, from Inflyte campaign reports (Dropbox "Feedback" folder) ----
// "Support from" = the header each Inflyte report prints. It means the DJ/team rated or
// downloaded the promo; it does NOT mean they played it out. Keep that wording.
// Deliberately left out for this audience: Don Diablo, Swanky Tunes (commercial EDM signal).
export const supporters = ["Richie Hawtin", "Joris Voorn", "Ceballos", "Ilario Alicante"]

export type Feedback = { quote: string; who: string; where?: string; track: string; rating?: number; source: "Inflyte" | "YouTube" }
export const feedback: Feedback[] = [
  { quote: "Strong musicality and groove. More of a listening track for me, but sounds great.", who: "Cam James", track: "Only You — Roxy Tones & INSCT", rating: 4, source: "Inflyte" },
  { quote: "It’s in rotation on Pure FM. Thanks for the music.", who: "Steve", where: "Pure FM, 106.8 Berlin", track: "Like I Do — INSCT, Johnny Chicago", rating: 4, source: "Inflyte" },
  { quote: "Such a solid and well-produced track.", who: "Nick Fiorucci", track: "Like I Do — INSCT, Johnny Chicago", rating: 5, source: "Inflyte" },
  { quote: "Love the vocal and the great piano and lead!", who: "Rigged Jason", where: "Rigged Sessions", track: "Deep Breath — INSCT, Scarlett Jackson", rating: 5, source: "Inflyte" },
  { quote: "Touch Nothing is the standout for me. Really like the late-night groove and tension.", who: "DJ Paolo Kana", track: "Touch Nothing — INSCT ft. DIONNE", rating: 3, source: "Inflyte" },
  { quote: "Beautiful vocal, pure euphoria.", who: "Kmin", where: "Radio Czech Republic", track: "Deep Breath — INSCT, Scarlett Jackson", rating: 4, source: "Inflyte" },
  { quote: "Great track for the summer, feel-good vibes coming from the speakers.", who: "Steve Silent", where: "Select Radio", track: "Worlds Apart — INSCT", rating: 4, source: "Inflyte" },
  { quote: "It reminds me of an evening when it’s not too late yet and everything is just beginning, when you feel alive.", who: "@truthface2610", where: "YouTube listener · translated from Russian", track: "I’ll find my way — INSCT, Maywald, Hartmut Kiss, Jordan Whitlock", source: "YouTube" },
]

// ---- Blog (live /blog/ page, checked 2026-12-04). Posts link to the live articles. ----
export const blogPosts = [
  { title: "Chill House vs Melodic House: Mood vs Drama", excerpt: "Chill house vs melodic house comes down to mood versus drama. Learn how each style…", date: "03 Dec 2026", slug: "chill-house-vs-melodic-house", img: "2026/12/bryzant_hero_kqh0yk30-768x429.jpg" },
  { title: "The History of Lounge and Downtempo Music", excerpt: "Explore the history of lounge and downtempo music, from easy listening roots to Café del Mar…", date: "02 Dec 2026", slug: "cafe-del-mar-history-of-lounge-and-downtempo-music", img: "2026/12/bryzant_hero_kw7r5ab2-768x419.jpg" },
  { title: "Afro House vs Organic House: Culture & Sound", excerpt: "Afro house vs organic house explained: compare their roots, percussion, instruments and mood…", date: "01 Dec 2026", slug: "afro-house-vs-organic-house-culture-sound", img: "2026/11/bryzant_hero_e02yexg_-768x419.jpg" },
  { title: "Afro House vs Melodic House: The Blend", excerpt: "How percussion-led grooves and emotional synth builds differ, and where they meet…", date: "29 Nov 2026", slug: "afro-house-vs-melodic-house", img: "2026/11/bryzant_hero_dmtvg9t3-768x429.jpg" },
  { title: "What Is Organic House? Sound and Origins", excerpt: "Learn the sound, the instruments behind it, and where the subgenre came from…", date: "28 Nov 2026", slug: "what-is-organic-house-sound-and-origins", img: "2026/11/bryzant_hero_ayf5gdsp-768x419.jpg" },
  { title: "Deep House Subgenres: Classic, Modern and Afro", excerpt: "From classic Chicago roots to modern melodic textures and afro rhythms…", date: "27 Nov 2026", slug: "deep-house-subgenres-classic-modern-afro", img: "2026/11/bryzant_hero_fmdyrimz-768x429.jpg" },
  { title: "What Is Melodic House? Sound and History", excerpt: "The sound, typical BPM, history and key artists of melodic house…", date: "26 Nov 2026", slug: "what-is-melodic-house-sound-history", img: "2026/11/bryzant_hero_z0rt1qnd-768x429.jpg" },
  { title: "Melodic House vs Indie Dance: The Overlap", excerpt: "Melodic house vs indie dance comes down to tempo, bass and vocals. Learn where they overlap…", date: "25 Nov 2026", slug: "melodic-house-vs-indie-dance-overlap", img: "2026/11/bryzant_hero_wiuoky1_-768x429.jpg" },
].map((p) => ({ ...p, category: "Themes", author: "Christian Fischer", url: `https://www.bestchilldeephouse.com/blog/${p.slug}/`, img: `https://www.bestchilldeephouse.com/wp-content/uploads/${p.img}` }))

// ---- Contact (live /contact/ page). The live phone number (+49 (0) 123 456 789) and the
// "Our Music Studio" text are theme placeholders, so they are left out on purpose. ----
export const contact = {
  address: ["Wahrener Str. 7", "04158 Leipzig", "Germany"],
  email: "bryzant@icloud.com",
}

// ---- About page FAQ (live /about-us/) ----
export const aboutFaqs = [
  { q: "Where is Best Chill Deep House based?", a: "In Leipzig, Germany. The label started there in 1999 as a record stall at the weekend market." },
  { q: "What kind of music do you release?", a: "Deep house and chill house with plenty of space and a patient, long groove, from artists in Germany, Portugal, West Africa and Japan." },
  { q: "Where can I hear it live?", a: "At our seasonal events in Leipzig, Berlin and Hamburg. Join the newsletter to hear about dates first." },
  { q: "How can I listen?", a: "Through our label releases and the hand-picked playlist on Spotify, plus mixes on YouTube and sets on SoundCloud." },
]
