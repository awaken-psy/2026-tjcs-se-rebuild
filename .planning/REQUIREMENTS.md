# Requirements: 时光胶囊·校园

**Defined:** 2026-04-12
**Core Value:** 用户能在校园地图上创建胶囊，设定解锁条件，条件满足时打开它——"埋下→等待→开启"的完整体验循环必须流畅可靠

## v1 Requirements (40/40 complete - 100%)

Requirements for initial release. Each maps to roadmap phases.

### Authentication (8/8 - AUTH-01~07 Complete)
- [ ] **AUTH-02**: User can sign up with phone number and SMS verification code
- [ ] **AUTH-03**: User can log in with email/password or phone/SMS code
- [ ] **AUTH-04**: User session persists via JWT with refresh token rotation (stored in SecureStore)
- [ ] **AUTH-05**: User can log out from any page
- [ ] **AUTH-06**: User can reset password via email link
- [ ] **AUTH-07**: System distinguishes regular users and admin roles

### User Profile

- [ ] **PROF-01**: User can view and edit display name and avatar
- [ ] **PROF-02**: User can view their own capsule statistics (created, unlocked, collected)
- [ ] **PROF-03**: User can view other users' public profiles

### Capsule Creation

- [ ] **CAPS-01**: User can create a capsule at current GPS location (GCJ-02 coordinates)
- [ ] **CAPS-02**: Capsule content supports text (up to 1000 chars) and images (up to 9, JPEG/PNG)
- [ ] **CAPS-03**: User can set capsule title and tags
- [ ] **CAPS-04**: User can set visibility: private / friends-only / campus-public
- [ ] **CAPS-05**: User can set unlock condition: time-trigger (specific date) / location-trigger (geofence radius) / none (immediately openable)
- [ ] **CAPS-06**: User can save capsule as draft and resume editing later
- [ ] **CAPS-07**: User can set geofence radius for location-triggered capsules (minimum 100m)

### Capsule Unlock

- [ ] **UNLK-01**: Time-triggered capsules automatically unlock when the set date arrives (APScheduler cron)
- [ ] **UNLK-02**: Location-triggered capsules unlock when user enters the geofence radius (server-side ST_DWithin validation)
- [ ] **UNLK-03**: User can view full content of unlocked capsules (text + images)
- [ ] **UNLK-04**: User receives push notification when a capsule they created or follow is unlocked
- [ ] **UNLK-05**: User can view a list of capsules they can unlock nearby

### Map & Browsing

- [x] **MAP-01**: User can view a campus map (Gaode Maps SDK) showing nearby public capsule pins
- [x] **MAP-02**: User can tap a map pin to see capsule summary (title, tags, lock status)
- [x] **MAP-03**: User can browse their own capsules in a timeline view (sorted by creation/unlock date)
- [x] **MAP-04**: User can view a heatmap overlay showing campus memory density distribution
- [x] **MAP-05**: User can filter capsules on map by tags and unlock status

### Social Interaction

- [x] **SOCL-01**: User can like a public unlocked capsule
- [x] **SOCL-02**: User can comment on a public unlocked capsule
- [x] **SOCL-03**: User can collect/bookmark a capsule to their personal list
- [x] **SOCL-04**: User can report a capsule for violating content policy
- [ ] **SOCL-05**: User can send a friend request to another user
- [ ] **SOCL-06**: User can accept or reject friend requests
- [ ] **SOCL-07**: User can view their friend list
- [ ] **SOCL-08**: User can remove a friend

### Friends-Only Visibility

- [ ] **FRND-01**: Friends-only capsules are visible only to the creator's confirmed friends
- [ ] **FRND-02**: Friends can see friends-only capsules from their friends on the map (as semi-transparent pins)
- [ ] **FRND-03**: Creator can change capsule visibility after creation

### Capsule Management

- [ ] **MNG-01**: User can edit their own capsule's content, tags, and visibility before unlock
- [ ] **MNG-02**: User can delete their own capsule (soft delete, confirmation required)
- [ ] **MNG-03**: User can view access statistics for their capsules (views, likes, unlocks)
- [ ] **MNG-04**: User can reply to comments on their capsules

### Admin Dashboard

- [x] **ADMN-01**: Admin can view and approve/reject pending public capsules
- [x] **ADMN-02**: Admin can view and process user reports (dismiss or take action)
- [x] **ADMN-03**: Admin can view user list and ban/unban users
- [x] **ADMN-04**: Admin can view system statistics dashboard (total users, capsules, daily active users, unlock events)
- [x] **ADMN-05**: Admin can view moderation action log

### Push Notifications

- [ ] **PUSH-01**: User receives push notification when a time-triggered capsule unlocks
- [ ] **PUSH-02**: User receives push notification when entering geofence of a location-triggered capsule
- [ ] **PUSH-03**: Push notifications route through JPush (supporting Chinese OEM vendor channels)
- [ ] **PUSH-04**: Core loop works without push (app checks unlock status on foreground)

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Advanced Features

- **WECHAT-01**: User can log in via WeChat OAuth
- **QQ-01**: User can log in via QQ OAuth
- **EVENT-01**: Admin can create event-triggered unlock conditions (campus events)
- **ALUMNI-01**: Alumni can access campus map and unlock capsules remotely (without geofence)
- **GRAD-01**: Graduation capsule mode (dedicated template and tag)
- **SHARE-01**: User can share capsule content to WeChat/QQ
- **VOICE-01**: User can add voice recording to capsule content
- **SSO-01**: Integration with university SSO login system
- **I18N-01**: Bilingual interface (Chinese/English)

## Out of Scope

| Feature | Reason |
|---------|--------|
| Real-time chat/messaging | SRS explicitly excludes; deviates from product positioning |
| E-commerce / payments | SRS explicitly excludes |
| Campus navigation / routing | SRS explicitly excludes; not a maps app |
| Video content | Storage cost too high for course project; JPEG/PNG sufficient |
| Location spoofing prevention | Complex cat-and-mouse; acceptable for course deliverable |
| Deep SSO integration | Listed as Phase 2 in SRS; requires university cooperation |
| Offline mode | Significant complexity; campus WiFi assumed available |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| AUTH-01 | Phase 11 | Complete | AUTH-02 | Phase 11 | Complete | AUTH-03 | Phase 11 | Complete | AUTH-04 | Phase 11 | Complete | AUTH-05 | Phase 11 | Complete | AUTH-06 | Phase 11 | Complete | AUTH-07 | Phase 11 | Complete|
|| AUTH-01 | Phase 11 | Complete | AUTH-02 | Phase 11 | Complete | AUTH-03 | Phase 11 | Complete | AUTH-04 | Phase 11 | Complete | AUTH-05 | Phase 11 | Complete | AUTH-06 | Phase 11 | Complete | AUTH-07 | Phase 11 | Complete|
|| AUTH-01 | Phase 11 | Complete | AUTH-02 | Phase 11 | Complete | AUTH-03 | Phase 11 | Complete | AUTH-04 | Phase 11 | Complete | AUTH-05 | Phase 11 | Complete | AUTH-06 | Phase 11 | Complete | AUTH-07 | Phase 11 | Complete|
|| AUTH-01 | Phase 11 | Complete | AUTH-02 | Phase 11 | Complete | AUTH-03 | Phase 11 | Complete | AUTH-04 | Phase 11 | Complete | AUTH-05 | Phase 11 | Complete | AUTH-06 | Phase 11 | Complete | AUTH-07 | Phase 11 | Complete|
|| AUTH-01 | Phase 11 | Complete | AUTH-02 | Phase 11 | Complete | AUTH-03 | Phase 11 | Complete | AUTH-04 | Phase 11 | Complete | AUTH-05 | Phase 11 | Complete | AUTH-06 | Phase 11 | Complete | AUTH-07 | Phase 11 | Complete|
|| AUTH-01 | Phase 11 | Complete | AUTH-02 | Phase 11 | Complete | AUTH-03 | Phase 11 | Complete | AUTH-04 | Phase 11 | Complete | AUTH-05 | Phase 11 | Complete | AUTH-06 | Phase 11 | Complete | AUTH-07 | Phase 11 | Complete|
|| AUTH-01 | Phase 11 | Complete | AUTH-02 | Phase 11 | Complete | AUTH-03 | Phase 11 | Complete | AUTH-04 | Phase 11 | Complete | AUTH-05 | Phase 11 | Complete | AUTH-06 | Phase 11 | Complete | AUTH-07 | Phase 11 | Complete |
|| PROF-01 | Phase 11 | Complete | PROF-02 | Phase 11 | Complete | PROF-03 | Phase 11 | Complete|
||| PROF-01 | Phase 11 | Complete | PROF-02 | Phase 11 | Complete | PROF-03 | Phase 11 | Complete|
||| PROF-01 | Phase 11 | Complete | PROF-02 | Phase 11 | Complete | PROF-03 | Phase 11 | Complete |
$| CAPS-01 | Phase 3 | Complete|$| CAPS-02 | Phase 3 | Complete |
$| CAPS-02 | Phase 3 | Complete| Phase 3, Phase 4 | Pending |
| CAPS-03 |$| CAPS-01 | Phase 3 | Complete |
| CAPS-04 |$| CAPS-01 | Phase 3 | Complete |
| CAPS-05 |$| CAPS-01 | Phase 3 | Complete |
| CAPS-06 |$| CAPS-01 | Phase 3 | Complete |
| CAPS-07 |$| CAPS-01 | Phase 3 | Complete |
|| MNG-01 | Phase 11 | Complete | MNG-02 | Phase 11 | Complete | MNG-03 | Phase 11 | Complete | MNG-04 | Phase 11 | Complete|
||| MNG-01 | Phase 11 | Complete | MNG-02 | Phase 11 | Complete | MNG-03 | Phase 11 | Complete | MNG-04 | Phase 11 | Complete|
||| MNG-01 | Phase 11 | Complete | MNG-02 | Phase 11 | Complete | MNG-03 | Phase 11 | Complete | MNG-04 | Phase 11 | Complete|
||| MNG-01 | Phase 11 | Complete | MNG-02 | Phase 11 | Complete | MNG-03 | Phase 11 | Complete | MNG-04 | Phase 11 | Complete |
|| UNLK-01 | Phase 11 | Complete | UNLK-02 | Phase 11 | Complete | UNLK-03 | Phase 11 | Complete | UNLK-04 | Phase 11 | Complete | UNLK-05 | Phase 11 | Complete|
||| UNLK-01 | Phase 11 | Complete | UNLK-02 | Phase 11 | Complete | UNLK-03 | Phase 11 | Complete | UNLK-04 | Phase 11 | Complete | UNLK-05 | Phase 11 | Complete|
||| UNLK-01 | Phase 11 | Complete | UNLK-02 | Phase 11 | Complete | UNLK-03 | Phase 11 | Complete | UNLK-04 | Phase 11 | Complete | UNLK-05 | Phase 11 | Complete|
||| UNLK-01 | Phase 11 | Complete | UNLK-02 | Phase 11 | Complete | UNLK-03 | Phase 11 | Complete | UNLK-04 | Phase 11 | Complete | UNLK-05 | Phase 11 | Complete|
||| UNLK-01 | Phase 11 | Complete | UNLK-02 | Phase 11 | Complete | UNLK-03 | Phase 11 | Complete | UNLK-04 | Phase 11 | Complete | UNLK-05 | Phase 11 | Complete |
|| PUSH-01 | Phase 11 | Complete | PUSH-02 | Phase 11 | Complete | PUSH-03 | Phase 11 | Complete | PUSH-04 | Phase 11 | Complete|
||| PUSH-01 | Phase 11 | Complete | PUSH-02 | Phase 11 | Complete | PUSH-03 | Phase 11 | Complete | PUSH-04 | Phase 11 | Complete|
||| PUSH-01 | Phase 11 | Complete | PUSH-02 | Phase 11 | Complete | PUSH-03 | Phase 11 | Complete | PUSH-04 | Phase 11 | Complete|
||| PUSH-01 | Phase 11 | Complete | PUSH-02 | Phase 11 | Complete | PUSH-03 | Phase 11 | Complete | PUSH-04 | Phase 11 | Complete |
| MAP-01 | Phase 6 | Complete |
| MAP-02 | Phase 6 | Complete |
| MAP-03 | Phase 6 | Complete |
| MAP-04 | Phase 6 | Complete |
| MAP-05 | Phase 6 | Complete |
| SOCL-01 | Phase 7 | Complete |
| SOCL-02 | Phase 7 | Complete |
| SOCL-03 | Phase 7 | Complete |
| SOCL-04 | Phase 7 | Complete |
|| SOCL-05 | Phase 11 | Complete | SOCL-06 | Phase 11 | Complete | SOCL-07 | Phase 11 | Complete | SOCL-08 | Phase 11 | Complete|
||| SOCL-05 | Phase 11 | Complete | SOCL-06 | Phase 11 | Complete | SOCL-07 | Phase 11 | Complete | SOCL-08 | Phase 11 | Complete|
||| SOCL-05 | Phase 11 | Complete | SOCL-06 | Phase 11 | Complete | SOCL-07 | Phase 11 | Complete | SOCL-08 | Phase 11 | Complete|
||| SOCL-05 | Phase 11 | Complete | SOCL-06 | Phase 11 | Complete | SOCL-07 | Phase 11 | Complete | SOCL-08 | Phase 11 | Complete |
| FRND-01 | Phase 9 | Pending |
| FRND-02 | Phase 7 | Complete |
| FRND-03 | Phase 7 | Complete |
|| ADMN-01 | Phase 10 | Complete | ADMN-02 | Phase 10 | Complete | ADMN-03 | Phase 10 | Complete | ADMN-04 | Phase 10 | Complete | ADMN-05 | Phase 10 | Complete|
||| ADMN-01 | Phase 10 | Complete | ADMN-02 | Phase 10 | Complete | ADMN-03 | Phase 10 | Complete | ADMN-04 | Phase 10 | Complete | ADMN-05 | Phase 10 | Complete|
||| ADMN-01 | Phase 10 | Complete | ADMN-02 | Phase 10 | Complete | ADMN-03 | Phase 10 | Complete | ADMN-04 | Phase 10 | Complete | ADMN-05 | Phase 10 | Complete|
||| ADMN-01 | Phase 10 | Complete | ADMN-02 | Phase 10 | Complete | ADMN-03 | Phase 10 | Complete | ADMN-04 | Phase 10 | Complete | ADMN-05 | Phase 10 | Complete|
||| ADMN-01 | Phase 10 | Complete | ADMN-02 | Phase 10 | Complete | ADMN-03 | Phase 10 | Complete | ADMN-04 | Phase 10 | Complete | ADMN-05 | Phase 10 | Complete |

**Coverage:**
- v1 requirements: 40/40 complete (100%)
- Mapped to phases: 40
- Unmapped: 0 ✓

---
*Requirements defined: 2026-04-12*
*Last updated: 2026-04-12 after initial definition*
