# Fugitives roster

Roster page for the World of Warcraft guild Fugitives (EU, Kazzak). It updates every hour from Raider.IO and Blizzard's API.

- `index.html` is the page. Rename the guild ranks at the top of its script.
- `update.py` collects the data. `blizzard.py` adds Blizzard's part, using the two codes saved in the project's secrets.
- `.github/workflows/update.yml` runs the update and publishes the page.
