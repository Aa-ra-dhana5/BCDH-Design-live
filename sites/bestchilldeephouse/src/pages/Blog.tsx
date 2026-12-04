import { ArrowUpRight } from "lucide-react"

import { Button } from "@/components/ui/button"
import { ext, Mono, NewsletterBand, PageHero, Section } from "@/components/site"
import { cn } from "@/lib/utils"
import { blogPosts } from "@/data"

type Post = (typeof blogPosts)[number]

// Articles themselves stay on WordPress; cards link to the live posts.
function PostMeta({ p, className }: { p: Post; className?: string }) {
  return (
    <Mono className={cn("text-muted-foreground", className)}>
      {p.category} <span className="mx-1.5 opacity-50">/</span> {p.date}
    </Mono>
  )
}

export default function Blog() {
  const [lead, ...rest] = blogPosts
  return (
    <>
      <PageHero
        crumb="Blog"
        eyebrow="Guides · Histories · Comparisons"
        title={
          <>
            Notes on deep, chill <span className="text-primary">and melodic house.</span>
          </>
        }
      >
        Where the subgenres came from, how they differ, and what to listen for. Written by Christian Fischer.
      </PageHero>

      <Section index="01" label="Latest">
        <a href={lead.url} {...ext} className="group grid md:grid-cols-[1.25fr_1fr]">
          <div className="overflow-hidden border-b border-border bg-soft md:border-r md:border-b-0">
            <img src={lead.img} alt="" loading="lazy" className="aspect-[16/9] h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.02]" />
          </div>
          <div className="flex flex-col px-6 py-9 md:px-10 md:py-12">
            <PostMeta p={lead} />
            <h2 className="mt-5 font-heading text-[30px] leading-[1.1] text-balance group-hover:text-primary md:text-[40px]">{lead.title}</h2>
            <p className="mt-4 leading-relaxed text-muted-foreground">{lead.excerpt}</p>
            <div className="mt-auto flex items-center justify-between pt-8">
              <span className="text-sm text-muted-foreground">By {lead.author}</span>
              <span className="flex items-center gap-1 text-sm font-medium text-primary">
                Read article <ArrowUpRight className="size-4" />
              </span>
            </div>
          </div>
        </a>
      </Section>

      <Section tone="soft" index="02" label="All articles" aside={<span>{blogPosts.length} posts</span>}>
        <div className="grid gap-px border-b border-border bg-border sm:grid-cols-2 lg:grid-cols-3">
          {rest.map((p) => (
            <a
              key={p.slug}
              href={p.url}
              {...ext}
              className="group flex flex-col bg-soft transition-colors hover:bg-card"
            >
              <div className="overflow-hidden border-b border-border">
                <img src={p.img} alt="" loading="lazy" className="aspect-[16/9] w-full object-cover transition-transform duration-500 group-hover:scale-[1.03]" />
              </div>
              <div className="flex flex-1 flex-col px-6 py-7">
                <PostMeta p={p} />
                <h3 className="mt-4 text-lg leading-snug font-medium tracking-tight group-hover:text-primary">{p.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{p.excerpt}</p>
                <span className="mt-auto flex items-center gap-1 pt-6 text-sm text-muted-foreground group-hover:text-primary">
                  Read <ArrowUpRight className="size-3.5" />
                </span>
              </div>
            </a>
          ))}
          {/* fillers keep the hairline grid closed when the last row is short */}
          {rest.length % 2 === 1 && <div className="hidden bg-soft sm:block lg:hidden" />}
          {Array.from({ length: (3 - (rest.length % 3)) % 3 }, (_, i) => (
            <div key={i} className="hidden bg-soft lg:block" />
          ))}
        </div>
        <div className="flex justify-center px-6 py-8">
          <Button asChild variant="outline" className="h-10 rounded-lg bg-card px-5">
            <a href="https://www.bestchilldeephouse.com/blog/" {...ext}>
              Load more articles <ArrowUpRight />
            </a>
          </Button>
        </div>
      </Section>

      <NewsletterBand index="03" title="New articles, quietly, in your inbox." />
    </>
  )
}
