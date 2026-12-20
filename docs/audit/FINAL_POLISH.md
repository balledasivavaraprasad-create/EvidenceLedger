# Status, entry and glass refinement

- Dashboard and history run states now use quiet sentence-case text rather than uppercase coloured pill badges. Labels still reflect actual backend states; completion is not presented as an evidence-verification seal.
- Paper lookup uses a short input instruction, readable paper titles and separate identifiers. Copy describes a lookup and available retraction notices without promising universal verification.
- A visible Sign in action sits beside Follow a claim. Its arrow and surface respond to hover, focus and press through existing motion infrastructure.
- The sign-in import is shared between the route and prefetching. Landing prefetches shortly after paint and on pointer/focus intent; failed prefetch remains recoverable. A browser regression verifies that the sign-in fields render while the session API is delayed. This improves page-code availability, not Render cold-start times or authentication response speed.
- Glass surfaces have separate inner layers for staggered entrance, preserving pointer movement on their outer layer. The hero tiles have a stronger depth response; touch retains scroll movement. Reduced motion remains supported.

Verification: lint/typecheck/build passed; 15 unit tests and 20 browser tests passed, plus a targeted prefetch regression rerun. Hero and dashboard screenshots at 390/1440px are in `final-polish/`. Populated dashboard screenshots use explicit test fixtures, not live research data. Backend contracts/security controls are unchanged. The upstream dependency advisory and live-account/email limitations from earlier reports remain.
