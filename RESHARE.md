# Daily reshares (automatic)

Each account posts 2 reshares a day, on top of its own story (8 AM):
- 12:00 PM Mountain: reshare 1
- 5:00 PM Mountain: reshare 2

At 8 AM, `reshare.py render` uses Instagram's Business Discovery API to pull recent public posts from the accounts below. It skips hiring, pricing, location and contest posts and anything already shared. Each pick becomes a story card showing the original post with the author's @handle and a credit line. The two accounts get different posts.

Sources: @hopebridge360, @actionbehaviorcenters, @bluesprigautism, @centriaautism, @learn.behavioral, @kyo_care, @autismspeaks (edit SOURCES in reshare.py).

Everything posted is logged in posted.log (`reshare1`/`reshare2` lines with the source post id).
