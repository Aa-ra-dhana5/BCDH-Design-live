// Vanilla JS for the static export. No framework, no build step.
(function () {
  "use strict"

  /* ---- mobile nav ---- */
  var menuBtn = document.getElementById("menu-btn")
  var mobileNav = document.getElementById("mobile-nav")
  if (menuBtn && mobileNav) {
    menuBtn.addEventListener("click", function () {
      var open = mobileNav.classList.toggle("hidden") === false
      menuBtn.setAttribute("aria-expanded", String(open))
      menuBtn.querySelector(".menu-icon-open").classList.toggle("hidden", open)
      menuBtn.querySelector(".menu-icon-close").classList.toggle("hidden", !open)
    })
  }

  /* ---- Spotify player: consent-gated embed shared across the page (DSGVO two-click) ---- */
  var CONSENT_KEY = "bcdh-spotify-consent"
  var barEl = document.getElementById("player-bar")
  var mobileBarEl = document.getElementById("mobile-listen-bar")
  var heroTrack = null
  var firstPlayBtn = document.querySelector("[data-play]")
  if (firstPlayBtn) heroTrack = { id: firstPlayBtn.dataset.id, title: firstPlayBtn.dataset.title, artist: firstPlayBtn.dataset.artist, length: firstPlayBtn.dataset.length }

  function hasConsent() { return localStorage.getItem(CONSENT_KEY) === "1" }
  function giveConsent() { localStorage.setItem(CONSENT_KEY, "1") }

  function renderMobileBar() {
    if (!mobileBarEl || !heroTrack) return
    mobileBarEl.innerHTML =
      '<div class="fixed inset-x-0 bottom-0 z-40 border-t border-border bg-background/95 p-3 backdrop-blur md:hidden">' +
      '<button type="button" id="mobile-listen-btn" class="group/button inline-flex shrink-0 items-center justify-center border border-transparent bg-clip-padding text-sm font-medium whitespace-nowrap transition-all outline-none select-none bg-primary text-primary-foreground hover:bg-primary/80 gap-1.5 h-11 w-full rounded-lg">' +
      '<svg class="fill-current" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><polygon points="6 3 20 12 6 21 6 3"></polygon></svg> Listen now, it&rsquo;s free</button></div>'
    document.getElementById("mobile-listen-btn").addEventListener("click", function () { playTrack(heroTrack) })
  }

  function renderPlayerBar(track) {
    if (!barEl) return
    var consent = hasConsent()
    barEl.innerHTML =
      '<div class="fixed inset-x-0 bottom-0 z-50 p-3 md:p-4"><div class="mx-auto flex max-w-3xl items-center gap-3 rounded-xl border border-border bg-card p-2 shadow-xl shadow-ink/10">' +
      (consent
        ? '<iframe title="' + track.title + ' on Spotify" src="https://open.spotify.com/embed/track/' + track.id + '?utm_source=generator&autoplay=1" class="h-20 min-w-0 flex-1 rounded-lg" allow="autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture" loading="lazy"></iframe>'
        : '<div class="flex min-w-0 flex-1 flex-wrap items-center gap-x-4 gap-y-2 px-2 py-1">' +
          '<div class="min-w-0 flex-1"><p class="truncate text-sm font-medium">' + track.title + ' <span class="text-muted-foreground">&middot; ' + track.artist + '</span></p>' +
          '<p class="text-xs text-muted-foreground">The player loads from Spotify, which may set cookies. <a href="https://www.bestchilldeephouse.com/privacy-policy/" class="underline underline-offset-2">Privacy</a></p></div>' +
          '<div class="flex items-center gap-2">' +
          '<button type="button" id="player-consent-btn" class="group/button inline-flex shrink-0 items-center justify-center border border-transparent bg-clip-padding font-medium whitespace-nowrap transition-all outline-none select-none bg-primary text-primary-foreground hover:bg-primary/80 gap-1 text-[0.8rem] h-7 px-2.5 rounded-lg">' +
          '<svg class="fill-current" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><polygon points="6 3 20 12 6 21 6 3"></polygon></svg> Load player</button>' +
          '<a href="https://open.spotify.com/track/' + track.id + '" target="_blank" rel="noopener noreferrer" class="group/button inline-flex shrink-0 items-center justify-center border border-transparent bg-clip-padding font-medium whitespace-nowrap transition-all outline-none select-none hover:bg-muted hover:text-foreground gap-1 text-[0.8rem] h-7 px-2.5 rounded-lg">Open in Spotify <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M7 17 17 7M7 7h10v10"/></svg></a>' +
          '</div></div>') +
      '<button type="button" id="player-close-btn" aria-label="Close player" class="grid size-9 shrink-0 place-items-center rounded-lg text-muted-foreground hover:bg-muted hover:text-foreground">' +
      '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M18 6 6 18M6 6l12 12"/></svg></button>' +
      '</div></div>'
    if (!consent) document.getElementById("player-consent-btn").addEventListener("click", function () { giveConsent(); renderPlayerBar(track) })
    document.getElementById("player-close-btn").addEventListener("click", function () { barEl.innerHTML = ""; renderMobileBar() })
  }

  function playTrack(track) { renderPlayerBar(track) }

  document.addEventListener("click", function (e) {
    var btn = e.target.closest("[data-play]")
    if (!btn) return
    playTrack({ id: btn.dataset.id, title: btn.dataset.title, artist: btn.dataset.artist, length: btn.dataset.length })
  })

  renderMobileBar()

  /* ---- home: listening-room ritual tabs ---- */
  var RITUALS = window.__RITUALS__ || null
  var tabs = document.getElementById("ritual-tabs")
  if (tabs && RITUALS) {
    tabs.addEventListener("click", function (e) {
      var btn = e.target.closest("[data-ritual]")
      if (!btn) return
      var key = btn.dataset.ritual
      var r = RITUALS.find(function (x) { return x.key === key })
      if (!r) return
      tabs.querySelectorAll(".ritual-tab").forEach(function (b) {
        var active = b.dataset.ritual === key
        b.setAttribute("aria-selected", String(active))
        b.className = "ritual-tab relative flex-1 px-4 py-3.5 text-left text-sm transition-colors md:flex-none md:px-5 md:py-4 " + (active ? "bg-ink-2 text-on-ink" : "text-on-ink-muted hover:text-on-ink")
        var marker = b.querySelector(".ritual-marker")
        if (marker) marker.remove()
        if (active) b.insertAdjacentHTML("afterbegin", '<span class="ritual-marker absolute inset-x-0 bottom-0 h-0.5 bg-glow md:inset-y-0 md:right-auto md:h-auto md:w-0.5"></span>')
      })
      var panel = document.getElementById("ritual-panel")
      var rows = r.tracks.map(function (t) {
        return '<li class="grid grid-cols-[2.5rem_1fr_auto] items-center gap-4 border-b border-ink-2/70 px-5 py-3 last:border-b-0 hover:bg-ink-2/50 md:grid-cols-[2.5rem_1.2fr_1fr_auto] md:px-6">' +
          '<button type="button" class="grid size-9 shrink-0 place-items-center rounded-lg border transition-colors border-on-ink/20 text-on-ink hover:border-glow hover:text-glow" aria-label="Play ' + t.title + '" data-play data-id="' + t.id + '" data-title="' + t.title + '" data-artist="' + t.artist + '" data-length="' + t.length + '"><svg class="ml-0.5 size-3.5 fill-current" viewBox="0 0 24 24"><polygon points="6 3 20 12 6 21 6 3"></polygon></svg></button>' +
          '<span class="min-w-0"><span class="block truncate text-on-ink">' + t.title + '</span><span class="block truncate text-sm text-on-ink-muted md:hidden">' + t.artist + '</span></span>' +
          '<span class="hidden truncate text-sm text-on-ink-muted md:block">' + t.artist + '</span>' +
          '<span class="font-mono text-xs text-on-ink-muted tabular-nums">' + t.length + '</span></li>'
      }).join("")
      panel.innerHTML =
        '<p class="border-b border-ink-2 px-5 py-4 text-on-ink md:px-6">' + r.when + '</p>' +
        '<div class="grid grid-cols-[2.5rem_1fr_auto] gap-4 border-b border-ink-2 px-5 py-2.5 font-mono text-[11px] tracking-[0.14em] text-on-ink-muted uppercase md:grid-cols-[2.5rem_1.2fr_1fr_auto] md:px-6"><span>#</span><span>Title</span><span class="hidden md:block">Artist</span><span>Time</span></div>' +
        "<ul>" + rows + "</ul>"
    })
  }

  /* ---- playlist: search + INSCT filter ---- */
  var search = document.getElementById("playlist-search")
  var rowsList = document.getElementById("track-list")
  var noMatch = document.getElementById("no-match")
  var rowCount = document.getElementById("row-count")
  var filterBtns = document.querySelectorAll(".playlist-filter")
  var totalRows = rowsList ? rowsList.querySelectorAll(".track-row").length : 0
  var ownOnly = false

  function applyFilter() {
    if (!rowsList) return
    var q = (search.value || "").trim().toLowerCase()
    var visible = 0
    rowsList.querySelectorAll(".track-row").forEach(function (row) {
      var matchesText = !q || row.dataset.title.indexOf(q) !== -1 || row.dataset.artist.indexOf(q) !== -1
      var matchesOwn = !ownOnly || row.dataset.own === "true"
      var show = matchesText && matchesOwn
      row.classList.toggle("hidden", !show)
      if (show) visible++
    })
    if (noMatch) noMatch.classList.toggle("hidden", visible !== 0)
    if (rowCount) rowCount.textContent = visible + " of " + totalRows
  }
  if (search) search.addEventListener("input", applyFilter)
  filterBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      ownOnly = btn.dataset.filter === "insct"
      filterBtns.forEach(function (b) {
        var active = b === btn
        b.setAttribute("aria-pressed", String(active))
        b.className = "playlist-filter rounded-md px-3 py-1.5 text-sm transition-colors " + (active ? "bg-primary text-primary-foreground" : "text-on-ink-muted hover:text-on-ink")
      })
      applyFilter()
    })
  })

  /* ---- newsletter form (prototype: on WordPress this posts to admin-ajax.php, action bryzant_newsletter_subscribe) ---- */
  document.querySelectorAll("[data-newsletter-form]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault()
      form.querySelector(".form-fields").classList.add("hidden")
      var done = form.querySelector(".form-done")
      done.classList.remove("hidden")
      done.classList.add("flex")
    })
  })

  /* ---- contact page: subject toggle + prototype submit ---- */
  var subjectGroup = document.getElementById("subject-group")
  if (subjectGroup) {
    subjectGroup.addEventListener("click", function (e) {
      var btn = e.target.closest(".subject-btn")
      if (!btn) return
      subjectGroup.querySelectorAll(".subject-btn").forEach(function (b) {
        var active = b === btn
        b.setAttribute("aria-pressed", String(active))
        b.className = "subject-btn " + (active ? "rounded-lg border border-primary bg-primary px-3.5 py-2 text-sm text-primary-foreground" : "rounded-lg border border-border bg-card px-3.5 py-2 text-sm text-muted-foreground hover:border-primary hover:text-foreground")
      })
    })
  }
  var contactForm = document.getElementById("contact-form")
  if (contactForm) {
    contactForm.addEventListener("submit", function (e) {
      e.preventDefault()
      contactForm.querySelector(".form-fields").classList.add("hidden")
      var done = contactForm.querySelector(".form-done")
      done.classList.remove("hidden")
      done.classList.add("flex")
    })
  }

  /* ---- accordion chevrons (native <details>) ---- */
  document.querySelectorAll("details").forEach(function (d) {
    d.addEventListener("toggle", function () {
      var chev = d.querySelector(".details-chevron")
      if (chev) chev.style.transform = d.open ? "rotate(180deg)" : "rotate(0deg)"
    })
  })
})()
