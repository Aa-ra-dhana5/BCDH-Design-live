import { useState, type FormEvent } from "react"
import { ArrowUpRight, Check, Mail, MapPin } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { ext, Mono, PageHero, Section } from "@/components/site"
import { contact, platforms } from "@/data"

const subjects = ["Demo submission", "Booking", "Press", "Something else"]

export default function Contact() {
  const [subject, setSubject] = useState(subjects[0])
  const [sent, setSent] = useState(false)

  // Prototype only. On WordPress this stays the existing contact form plugin.
  function submit(e: FormEvent) {
    e.preventDefault()
    setSent(true)
  }

  return (
    <>
      <PageHero
        crumb="Contact"
        eyebrow="Leipzig · Germany"
        title={
          <>
            Get in <span className="text-primary">touch.</span>
          </>
        }
      >
        Demos, bookings, press, or a track you think belongs on the playlist. Write to us below or by email.
      </PageHero>

      <Section index="01" label="Write to us">
        <div className="grid md:grid-cols-[1.4fr_1fr]">
          <div className="border-b border-border px-6 py-12 md:border-r md:border-b-0 md:px-10 md:py-16">
            {sent ? (
              <div className="flex min-h-80 flex-col justify-center gap-3">
                <Check className="size-7 text-primary" />
                <p className="font-heading text-3xl">Thanks, message sent.</p>
                <p className="text-muted-foreground">We’ll reply to the email address you gave us.</p>
              </div>
            ) : (
              <form onSubmit={submit} className="grid gap-5">
                <div className="grid gap-5 sm:grid-cols-2">
                  <div className="grid gap-2">
                    <Label htmlFor="name">Your name</Label>
                    <Input id="name" required autoComplete="name" className="h-11 rounded-lg bg-card" />
                  </div>
                  <div className="grid gap-2">
                    <Label htmlFor="cemail">Your email</Label>
                    <Input id="cemail" type="email" required autoComplete="email" className="h-11 rounded-lg bg-card" />
                  </div>
                </div>
                <fieldset className="grid gap-2">
                  <legend className="mb-2 text-sm font-medium">Subject</legend>
                  <div className="flex flex-wrap gap-2">
                    {subjects.map((s) => (
                      <button
                        key={s}
                        type="button"
                        aria-pressed={subject === s}
                        onClick={() => setSubject(s)}
                        className={
                          subject === s
                            ? "rounded-lg border border-primary bg-primary px-3.5 py-2 text-sm text-primary-foreground"
                            : "rounded-lg border border-border bg-card px-3.5 py-2 text-sm text-muted-foreground hover:border-primary hover:text-foreground"
                        }
                      >
                        {s}
                      </button>
                    ))}
                  </div>
                </fieldset>
                <div className="grid gap-2">
                  <Label htmlFor="message">Message</Label>
                  <Textarea
                    id="message"
                    required
                    rows={6}
                    placeholder={subject === "Demo submission" ? "Tell us about the track and paste a private SoundCloud or Dropbox link." : ""}
                    className="rounded-lg bg-card"
                  />
                </div>
                <p className="text-xs text-muted-foreground">
                  We only use your details to reply.{" "}
                  <a href="https://www.bestchilldeephouse.com/privacy-policy/" className="underline underline-offset-2">
                    Datenschutzerklärung
                  </a>
                </p>
                <div>
                  <Button type="submit" size="lg" className="h-11 rounded-lg px-6">
                    Send message
                  </Button>
                </div>
              </form>
            )}
          </div>

          <div className="flex flex-col bg-soft">
            <div className="border-b border-border px-6 py-8 md:px-8">
              <MapPin className="size-5 text-primary" strokeWidth={1.5} />
              <Mono className="mt-6 text-muted-foreground">Address</Mono>
              <address className="mt-2 leading-relaxed not-italic">
                {contact.address.map((l) => (
                  <span key={l} className="block">
                    {l}
                  </span>
                ))}
              </address>
            </div>
            <div className="border-b border-border px-6 py-8 md:px-8">
              <Mail className="size-5 text-primary" strokeWidth={1.5} />
              <Mono className="mt-6 text-muted-foreground">Email</Mono>
              <a href={`mailto:${contact.email}`} className="mt-2 block font-medium hover:text-primary">
                {contact.email}
              </a>
            </div>
            <div className="flex-1 px-6 py-8 md:px-8">
              <Mono className="text-muted-foreground">Elsewhere</Mono>
              <ul className="mt-3 divide-y divide-border border-y border-border">
                {platforms.map((p) => (
                  <li key={p.name}>
                    <a href={p.href} {...ext} className="group flex items-center justify-between py-3 text-sm">
                      <span>
                        {p.name} <span className="text-muted-foreground">· {p.what}</span>
                      </span>
                      <ArrowUpRight className="size-4 text-muted-foreground group-hover:text-primary" />
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </Section>
    </>
  )
}
