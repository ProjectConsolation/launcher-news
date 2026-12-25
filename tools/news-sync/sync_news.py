#!/usr/bin/env python3
"""Mirror Discord #announcements and #showcases into news.json for the launcher.

Reads recent messages with a Discord bot token and writes a news.json the
launcher fetches. Standard library only, so it runs in CI with no pip install.

Environment:
  DISCORD_BOT_TOKEN        bot token (store as a GitHub Actions secret)
  GUILD_ID                 server id (used to build message deep links)
  ANNOUNCEMENTS_CHANNEL_ID #announcements channel id  -> "announcements"
  SHOWCASES_CHANNEL_ID     #showcases channel id       -> "showcases"
  NEWS_LIMIT               messages per channel (default 12)
  OUTPUT                   output path (default news.json)

Create the bot at https://discord.com/developers, enable the
"Message Content Intent", invite it with View Channel + Read Message History,
and copy channel ids with Discord Developer Mode (right-click > Copy ID).
"""
import json
import os
import sys
import urllib.request
import urllib.error

API = "https://discord.com/api/v10"
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")


def get_messages(channel_id, token, limit):
    req = urllib.request.Request(
        f"{API}/channels/{channel_id}/messages?limit={limit}",
        headers={"Authorization": f"Bot {token}", "User-Agent": "ConsolationNewsSync/1.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def first_image(msg):
    for att in msg.get("attachments", []):
        name = (att.get("filename") or "").lower()
        if att.get("content_type", "").startswith("image/") or name.endswith(IMAGE_EXT):
            return att.get("url")
    for emb in msg.get("embeds", []):
        for key in ("image", "thumbnail"):
            if emb.get(key, {}).get("url"):
                return emb[key]["url"]
    return ""


def title_and_body(msg):
    for emb in msg.get("embeds", []):
        if emb.get("title"):
            return emb["title"], emb.get("description", "") or (msg.get("content") or "")
    content = (msg.get("content") or "").strip()
    if not content:
        return "Update", ""
    lines = content.splitlines()
    title = lines[0].lstrip("# ").strip()[:120] or "Update"
    body = content[len(lines[0]):].strip() or content
    return title, body


def excerpt(text, n=220):
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def author_name(msg):
    a = msg.get("author", {})
    return a.get("global_name") or a.get("username") or "Unknown"


def to_items(messages, guild_id, channel_id, kind):
    items = []
    for m in messages:
        if m.get("type") not in (0, None):  # 0 = default message
            continue
        title, body = title_and_body(m)
        text = body or (m.get("content") or "")
        image = first_image(m)
        if not text and not image:
            continue
        item = {
            "id": m["id"],
            "title": title,
            "excerpt": excerpt(text),
            "date": (m.get("timestamp") or "")[:10],
            "image": image,
            "url": f"https://discord.com/channels/{guild_id}/{channel_id}/{m['id']}",
        }
        if kind == "announcements":
            item["category"] = "Patch notes"
        else:
            item["author"] = author_name(m)
        items.append(item)
    return items


def main():
    token = os.environ.get("DISCORD_BOT_TOKEN")
    guild = os.environ.get("GUILD_ID", "")
    ann_ch = os.environ.get("ANNOUNCEMENTS_CHANNEL_ID", "")
    show_ch = os.environ.get("SHOWCASES_CHANNEL_ID", "")
    limit = int(os.environ.get("NEWS_LIMIT", "12"))
    output = os.environ.get("OUTPUT", "news.json")
    if not token:
        print("DISCORD_BOT_TOKEN is required", file=sys.stderr)
        return 1

    feed = {"updated": None, "announcements": [], "showcases": []}
    try:
        from datetime import datetime, timezone
        feed["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        def build(channel_id, kind):
            raw = get_messages(channel_id, token, limit)
            items = to_items(raw, guild, channel_id, kind)
            print(f"{kind}: fetched {len(raw)} messages, {len(items)} usable")
            if raw and not items:
                print("  NOTE: messages returned no readable content/attachments — "
                      "enable the bot's Message Content Intent (Dev Portal > Bot).")
            return items

        if ann_ch:
            feed["announcements"] = build(ann_ch, "announcements")
        if show_ch:
            feed["showcases"] = build(show_ch, "showcases")
    except urllib.error.HTTPError as e:
        print(f"Discord API error {e.code}: {e.read().decode('utf-8', 'replace')}", file=sys.stderr)
        return 2
    except urllib.error.URLError as e:
        print(f"Network error: {e}", file=sys.stderr)
        return 2

    with open(output, "w", encoding="utf-8") as f:
        json.dump(feed, f, indent=2, ensure_ascii=False)
    print(f"Wrote {output}: {len(feed['announcements'])} announcements, {len(feed['showcases'])} showcases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
