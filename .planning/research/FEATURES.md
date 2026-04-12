# Features Research

**Domain:** Campus location-based memory / digital time capsule mobile app
**Researched:** 2026-04-12
**Mode:** Ecosystem — "What do time capsule / location-based memory apps typically have?"

---

## Core Loop Analysis

The entire product lives or dies on one emotional sequence:

```
BURY  →  WAIT  →  OPEN
(anticipation) (tension) (payoff)
```

Each stage must be treated as a first-class UX surface.

### Stage 1: BURY (Creation)

The act of creation must feel **ceremonial, not utilitarian**. Users are not uploading a file — they are planting something. Key design implications:

- GPS lock must be visible and trustworthy before submission. Users need to see exactly where their capsule will land on the campus map, not just coordinates.
- The moment of "burying" must have a clear ending state. A confirmation animation, a sound cue, or a visual "capsule goes underground" metaphor communicates finality. Without it, users are uncertain whether they completed the action.
- Unlock condition selection (time vs. location) must be presented as a meaningful choice, not a form field. The two modes create different emotional registers: time-unlock is a "letter to future self / others," location-unlock is a "come back here to remember."
- Content entry must support text + images natively. No one will type an essay on mobile — short emotional notes with photos is the dominant use pattern.
- Draft saving is essential. Campus life is interrupted (class bells, friends, low battery). If creation can't be paused, users will abandon mid-way and not return.

### Stage 2: WAIT (Tension maintenance)

The waiting period is a retention risk. Users may forget the capsule exists, or lose interest before the unlock condition is met. Key design implications:

- Users need a "my capsules" view that makes waiting feel alive — showing days remaining, unlock progress, or a dormant capsule icon on the map. Invisible capsules become forgotten capsules.
- For location-unlock capsules, users need to **know when they are near** the geofence. A passive "you're nearby" nudge (not a push notification — more subtle) keeps the emotional tension active.
- The system must never send a false unlock trigger. A premature or missed unlock is an emotional anti-climax that breaks trust in the product. Geofence dwell-time requirements (≥15 seconds inside radius) should be implemented to prevent drive-by GPS drift triggers.

### Stage 3: OPEN (Payoff)

The unlock moment is the highest-emotion event in the product. It must feel **different** from other app interactions.

- The reveal must have a distinct animation / transition. Opening feels different from browsing. A "capsule opening" visual metaphor is not decoration — it is the product.
- After opening, the content must be re-accessible forever (not a one-time view). Users will want to revisit opened capsules in a timeline or archive.
- For public capsules, the unlock moment can be social — reactions from the capsule's author (if still a user) or from peers who discover it later.
- Location-unlock capsules that are opened by a different user than the one who buried them (discoverer mechanic) create a cross-generational connection — this is the unique emotional value for alumni visiting campus.

---

## Table Stakes Features

Features without which the core loop is broken and users will feel the product is unfinished.

| Feature | Why Expected | Complexity | Notes |
|---|---|---|---|
| GPS-pinned capsule creation | Core mechanic — without GPS precision the product has no identity | Medium | Must show map preview before confirm; requires Amap SDK permission handling |
| Time-based unlock | Expected from "time capsule" naming alone | Low | Server-side scheduled job; no real-time pressure |
| Location-based unlock (geofence) | Differentiates from plain diary apps; drives re-visit behavior | High | Amap SDK geofence + background location permission; Android and iOS behave differently |
| Text + multi-image content | Minimum viable emotional content; text-only feels sparse | Medium | 9 image limit per PROJECT.md; need upload + CDN |
| "My capsules" list view | Users must see what they've buried — absence creates anxiety and abandonment | Low | Timeline or card list sorted by unlock date |
| Campus map view of public capsules | Spatial discovery is the differentiating UX vs generic diary apps | Medium | Cluster markers at zoom levels; Amap markers overlay |
| Public / private / friends visibility | Privacy control is table stakes for Chinese social apps; users will not post if they can't control audience | Low | Three-tier visibility model |
| Unlock notification | Users need to know when a time-unlock fires while app is closed | Medium | Push notification (FCM/APNs); requires notification permission |
| Capsule detail / content view | The "opening" experience; must display content with images in full quality | Low | Standard photo viewer pattern |
| Account system (email + password) | Required for persistence, cross-device, and social features | Medium | JWT auth per PROJECT.md |
| Like / comment on public capsules | Bare minimum social layer; without it, public capsules feel like shouting into a void | Low | Standard interaction pattern |
| Report / moderation | Required for campus context where real identities (however implicit) are in play | Low | Flag queue fed to admin backend |
| Admin backend | Required for content compliance in Chinese app context | Medium | Web-based admin panel |

---

## Differentiators

Features that make this a *campus time capsule* rather than a generic memory app. These are what justify the product's existence in a crowded market.

### D1: Location-Locked Campus Geofences (Cross-Generational Discovery)

**What:** A time-unlock capsule buried by a 2025 student can be *discovered* by any student who visits that GPS location after the capsule unlocks — not just the author. The app shows "there's a capsule here buried by Class of 2025" when future users walk past.

**Why it differentiates:** Generic time capsule apps (TimeLock, Capsula) are author-only. The discoverer mechanic creates cross-generational emotional connections that are unique to a fixed-geography campus setting. An alumnus revisiting their old dormitory, or a freshman walking past the freshman orientation plaza, encountering a capsule from three years ago — this is the product's signature experience.

**Complexity:** High — requires public unlock logic that separates "visible after unlock date" from "accessible only to author."

---

### D2: Campus Landmark Tagging

**What:** Pre-seeded named locations (teaching building, library, dormitory clusters, cafeteria, sports field) that users can anchor capsules to, rather than raw coordinates. Capsule shows "buried at 图书馆前广场" not "31.2345°N, 121.4678°E."

**Why it differentiates:** Raw GPS coordinates are meaningless for memory. Named campus landmarks create emotional resonance and help discoverers understand the memory's context. A capsule "buried at 老图书馆台阶" carries narrative weight that coordinates do not.

**Complexity:** Low-Medium — a static POI dataset for the campus, matched to geofence zones.

---

### D3: Graduation Capsule Mode

**What:** A special capsule type created during graduation week, sealed for 1, 3, or 5 years, visible to all future students after the unlock date. Pre-seeded with graduation-specific prompts: "what I wish I had known freshman year," "the spot that meant most to me," "my message to the class that comes after."

**Why it differentiates:** Graduation is the highest-emotion event in a student's campus life. Apps that ignore this event miss the user's peak motivation window. A dedicated graduation mode creates ritual, gives the app an annual activation moment, and generates the most emotionally durable content in the system.

**Complexity:** Low — a capsule template + tagged content type; no new technical primitives needed.

---

### D4: Campus Memory Heatmap

**What:** An aggregated visualization layer on the campus map showing where capsule density is highest — which spots accumulate the most memories over time.

**Why it differentiates:** Generic map views show individual markers. A heatmap shows the emotional geography of the campus — which spaces generate memories vs. which are forgotten. This creates a meta-narrative about campus life that no individual capsule can express. Also serves as a discovery surface.

**Complexity:** Medium — heatmap tile generation from PostGIS capsule coordinates; Amap heatmap layer overlay.

---

### D5: "Years Later" Notifications

**What:** When a user opens a time-unlock capsule they buried, they receive contextual framing: "You buried this 847 days ago, at the start of your second year." When a public capsule is discovered, the discoverer sees: "This was buried by a student who graduated in 2025."

**Why it differentiates:** Time delta framing activates nostalgia and emotional resonance far more than a plain date. The emotional hit of "I buried this 2 years ago" is qualitatively different from just seeing the content. This is a low-cost, high-impact differentiator that no generic time capsule app currently emphasizes.

**Complexity:** Low — a display formatting decision, not a technical feature.

---

### D6: Capsule Chain (Optional, Phase 2+)

**What:** A capsule that, when opened, contains a "response slot" — the opener can add a layer and re-seal it for another future date or return trip. Graduated students can add to a capsule that was opened by a current student.

**Why it differentiates:** Creates an ongoing, cross-generational dialogue at a physical location on campus. Turns the time capsule from a one-way broadcast into an evolving artifact of campus culture.

**Complexity:** High — complex data model and moderation overhead. Mark as Phase 2+ candidate, not MVP.

---

## Anti-Features

Things that would harm the product. Build none of these.

### AF1: Real-Time Chat or Messaging

**What:** Direct messaging between users, group chats, live comment threads.

**Why harmful:** Destroys the product's identity. The emotional core is *asynchronous* and *delayed* — the waiting is the point. Adding real-time chat turns this into a campus WeChat clone competing against WeChat. Users have WeChat. They do not have a campus time capsule. PROJECT.md already correctly excludes this.

**What to do instead:** Comments on capsules after unlock are acceptable — they are asynchronous, post-reveal, and social without being live.

---

### AF2: Continuous Background GPS Tracking

**What:** Constantly polling the user's GPS to pre-fetch nearby capsules or track movement patterns (à la Google Maps Timeline).

**Why harmful:** (1) Battery drain — constant GPS kills battery within hours; users will uninstall. (2) Privacy optics in Chinese regulatory context — location data collection is heavily scrutinized under PIPL. (3) Trust erosion — if users feel surveilled, they will not deposit intimate content. Android requires explicit "always allow" location permission for background geofencing; many users deny this.

**What to do instead:** Passive geofence monitoring using OS-level geofencing APIs (not continuous GPS polling). Use Amap SDK's geofence API which handles this via the OS, with minimum 100m radius and ≥15 second dwell time to prevent false triggers. Activate precise GPS only when user explicitly opens the map view.

---

### AF3: Over-Notification

**What:** Sending push notifications for likes, comments, new public capsules nearby, weekly summaries, "you haven't visited your capsules in X days."

**Why harmful:** Push fatigue research shows users who receive irrelevant or frequent notifications uninstall or disable notifications entirely — both outcomes are worse than sending nothing. For a memory/nostalgia app where the emotional register is calm and reflective, aggressive notifications are a category mismatch.

**What to do instead:** Restrict push notifications to two event types only: (a) a capsule the user created has unlocked; (b) a location-unlock capsule is within geofence range. All other social interactions (likes, comments) surface as in-app badge counts only, never as push interruptions.

---

### AF4: Social Feed Optimization / Algorithmic Discovery

**What:** A ranked content feed showing "popular capsules," "trending locations," "capsules similar to ones you've liked."

**Why harmful:** Turns an intimate, place-based memory product into a social media feed. Algorithmic feeds optimize for engagement, which shifts content toward performative and viral rather than personal and reflective. This contradicts the product's emotional core.

**What to do instead:** Discovery is map-based and location-driven. Users find capsules by going to places, not by scrolling a feed. The only "feed" is chronological: the user's own capsule timeline.

---

### AF5: Video Content

**What:** Allowing video uploads inside capsules.

**Why harmful:** Storage and bandwidth costs are disproportionate to value for a course-deadline project. A 1-minute 1080p video is ~100MB; at scale this creates infrastructure cost and upload UX friction. PROJECT.md correctly excludes this.

**What to do instead:** Photos + text covers 95% of emotional memory content. If video is ever added, it should be post-MVP with explicit CDN and compression pipeline.

---

### AF6: Gamification Badges / Points / Leaderboards

**What:** Achievement badges for burying N capsules, leaderboards of "most active memory makers," streaks for visiting locations.

**Why harmful:** Gamification reframes the emotional act of creating memories as a score-optimization task. It attracts engagement-maximizing behavior (burying low-quality capsules for points) while alienating the reflective users who are the product's actual target audience.

**What to do instead:** The "reward" for using the product is the emotional payoff of opening a capsule. The product should celebrate that moment (unlock animation, time-delta framing) not points accumulation.

---

## Feature Dependencies

```
Account System
  └─> Capsule Creation
        └─> GPS Location Capture (Amap SDK)
        └─> Media Upload (images to CDN)
        └─> Unlock Condition Selection
              ├─> Time Unlock
              │     └─> Server-side scheduled unlock job
              │     └─> Push notification on unlock
              └─> Location Unlock
                    └─> Amap Geofence API (background, OS-level)
                    └─> Geofence entry notification (foreground + background)
        └─> Visibility Setting (private / friends / campus public)
        └─> Draft Saving

My Capsules View
  └─> Requires Account System
  └─> Capsule timeline/list
  └─> Unlock status display

Campus Map View
  └─> Requires Amap SDK (map rendering)
  └─> Shows public capsules as markers (locked/unlocked state)
  └─> Heatmap layer (depends on capsule density data from PostGIS)
  └─> Requires capsule visibility: campus public

Social Interactions (like / comment / collect)
  └─> Requires capsule to be unlocked AND visibility: campus public
  └─> Like and comment are independent of each other

Report / Moderation
  └─> Requires Social Interactions (report target = public capsule)
  └─> Feeds Admin Backend

Admin Backend
  └─> Independent web interface
  └─> Requires Account System (admin role)
  └─> Capsule moderation queue (requires public capsule data)
  └─> User management

Graduation Capsule Mode
  └─> Capsule Creation (template variant — no new technical primitives)
  └─> Time Unlock (sealed for 1/3/5 years)
  └─> Campus public visibility

Campus Landmark Tagging
  └─> Static POI dataset (one-time setup)
  └─> GPS Location Capture (match coordinate to nearest POI)
  └─> Map View (display POI names instead of coordinates)

"Years Later" Notification Framing
  └─> Time Unlock (triggered on unlock event)
  └─> Capsule creation timestamp (already stored)
  └─> Display logic only — no new infrastructure
```

### Critical path for MVP

Account System → Capsule Creation (with GPS + time-unlock) → My Capsules View → Unlock Notification

Everything else is additive. Location-unlock (geofence) is the highest-complexity MVP feature and should be de-risked early (Phase 1 spike recommended).

---

## MVP Recommendation

Prioritize for first shippable version:

1. Account system (email/password, JWT)
2. Capsule creation: GPS pin, text + images, time-unlock only
3. My capsules list with unlock status
4. Time-unlock job + push notification on unlock
5. Campus map view (public capsules, locked/unlocked markers)
6. Like / comment on unlocked public capsules
7. Admin backend (moderation queue + user management)

**Introduce in second phase (after MVP):**
- Location-unlock (geofence) — highest technical risk; validate core loop without it first
- Campus landmark tagging — enhances UX but not critical to proving the loop
- Heatmap visualization — requires capsule density to be meaningful

**Defer indefinitely:**
- Capsule chain mechanic — complex data model, premature optimization
- Any real-time social feature — contradicts product identity

---

## Confidence Assessment

| Area | Confidence | Source basis |
|---|---|---|
| Time capsule app table stakes | HIGH | Multiple App Store apps analyzed + competitor research |
| Geofence unlock mechanics and pitfalls | HIGH | Official Android/iOS developer docs + geofencing implementation guides |
| Campus/nostalgia emotional design | MEDIUM | Academic research on university nostalgia + Chinese campus app competitive analysis |
| Chinese regulatory constraints (PIPL, content moderation) | MEDIUM | Contextual knowledge; formal PIPL compliance details need legal verification |
| Specific Amap SDK geofence behavior | MEDIUM | Amap is documented but specifics verified via general geofence patterns; stack research should verify API limits |
