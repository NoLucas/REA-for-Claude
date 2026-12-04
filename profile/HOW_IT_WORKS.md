# How this works

`build_readme.py` fills the marker blocks (`<!-- repos starts -->` ... `<!-- repos ends -->`) in `README.md` with data from the GitHub REST API: recently pushed public repositories and recent public commits. The Projects column is hand-written (private repositories, so no links). `.github/workflows/build.yml` runs it every 6 hours and on every push.

To use it as your GitHub profile README, copy the contents of this folder into a repository named exactly like your username (`NoLucas/NoLucas`).
