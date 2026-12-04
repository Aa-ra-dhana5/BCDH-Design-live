import { renderToStaticMarkup } from "react-dom/server"
import { createElement } from "react"
import * as Icons from "lucide-react"
import fs from "node:fs"

const want = {
  ArrowUpRight: "size-4",
  Play: "size-4",
  Pause: "size-4",
  Check: "size-5",
  Menu: "size-4",
  X: "size-4",
  SkipForward: "size-5",
  Headphones: "size-5",
  Sparkles: "size-5",
  Moon: "size-5",
  Search: "size-4",
  ArrowRight: "size-4",
  MapPin: "size-5",
  Mail: "size-5",
  Disc3: "size-5",
  Radio: "size-5",
  CalendarDays: "size-5",
}

const out = {}
for (const name of Object.keys(want)) {
  const Icon = Icons[name]
  out[name] = renderToStaticMarkup(createElement(Icon, { strokeWidth: 1.5 }))
}
fs.writeFileSync(new URL("./icons.json", import.meta.url), JSON.stringify(out, null, 2))
console.log("wrote", Object.keys(out).length, "icons")
