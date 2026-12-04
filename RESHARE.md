# Daily reshares (automatic)

Each account posts 2 reshares a day, on top of its own story (8 AM):
- 12:00 PM Mountain: reshare 1
- 5:00 PM Mountain: reshare 2

At 8 AM, `reshare.py render` reads each organization's RSS feed, skips hiring/pricing/location/contest items and anything already shared, and renders a "Worth a read" story card crediting the organization. (Instagram's API does not let this app read other accounts' posts, so we share their articles instead.)

Sources (RSS article feeds, headline + credit only, never their images): LEARN Behavioral, Autism Parenting Magazine, Autism Society, Kyo, BlueSprig (ABA); BACB, LEARN, APM, Autism Society, Kyo (Academy). Edit FEEDS/SOURCES in reshare.py.

Everything posted is logged in posted.log (`reshare1`/`reshare2` lines with the source post id).
