# News sync (Discord → news.json)

Mirrors the Discord **#announcements** and **#showcases** channels into a
`news.json` the launcher fetches. The launcher reads it from
`NewsFeedUrl` (see `src/Bridge/LauncherBridge.cs`); point that at the raw URL
of wherever this file is committed, e.g.
`https://raw.githubusercontent.com/<org>/<repo>/main/news.json`.

## One-time Discord setup
1. Create an application + bot at <https://discord.com/developers/applications>.
2. Under **Bot**, enable the **Message Content Intent**.
3. Invite the bot to the server with **View Channel** + **Read Message History**
   (no message-send permission needed).
4. In Discord, enable **Settings → Advanced → Developer Mode**, then right-click
   each channel → **Copy Channel ID**, and the server title → **Copy Server ID**.

## Run locally
```bash
export DISCORD_BOT_TOKEN=xxxxx
export GUILD_ID=000000000000000000
export ANNOUNCEMENTS_CHANNEL_ID=000000000000000000
export SHOWCASES_CHANNEL_ID=000000000000000000
python tools/news-sync/sync_news.py          # writes ./news.json
```

## Run in CI (recommended — option 1, no server)
`.github/workflows/news.yml` runs this on a schedule and commits `news.json`.
Set in the repo:
- **Secret** `DISCORD_BOT_TOKEN`
- **Variables** `GUILD_ID`, `ANNOUNCEMENTS_CHANNEL_ID`, `SHOWCASES_CHANNEL_ID`

The committed `news.json` is then served by `raw.githubusercontent.com`, which
sends permissive CORS headers — but the launcher fetches it host-side anyway, so
there are no browser restrictions.

## news.json schema
```json
{
  "updated": "2026-12-25T00:00:00Z",
  "announcements": [
    { "id": "...", "title": "...", "category": "Patch notes",
      "date": "YYYY-MM-DD", "excerpt": "...", "image": "https://...", "url": "https://discord.com/channels/.../.../..." }
  ],
  "showcases": [
    { "id": "...", "title": "...", "author": "...",
      "date": "YYYY-MM-DD", "excerpt": "...", "image": "https://...", "url": "https://..." }
  ]
}
```
The launcher shows the latest announcements as **Latest update** and showcases as
**Featured** on Home, with the full lists under **News**. Cards open their `url`.
