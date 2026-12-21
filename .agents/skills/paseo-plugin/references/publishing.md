# Paseo Plugin Publishing

## Publish

Follow [Publishing](https://paseo.sh/docs/plugins/publishing.md) to publish on npm or Git and to submit to the registry.

To maintain the listing page yourself, put `OVERVIEW.md` beside `paseo-plugin.json` and include it in the npm package. Without it, the registry reviewer writes the page. Explain these points in order:

1. What the plugin does.
2. How it works, if that is not obvious.
3. Setup: settings, accounts, tokens, external tools, and supported operating systems and Paseo versions.
4. Capabilities, settings, the data it reads and where it sends that data, permissions, and limits.

Use plain facts and sentence case. Do not include installation commands. The validator rejects `paseo plugin add`, `npm install`, and `npm i` anywhere in the overview. Also leave out badges, changelogs, and marketing.

When preparing screenshots for `paseo-plugin.json`, capture default `media` in English (`Settings -> Language -> English`). Put localized screenshots in `translations.<locale>.media` using the same package-relative paths or HTTPS URLs, and include any local asset folders in `package.json` `files`. English visitors always see default `media`. Non-English visitors match the exact language tag, then the base tag, then default `media`. Card thumbnails fall back to default `media` when localized `media` is empty or video-only.

Before (English default only):

```json
{
  "id": "review-tools",
  "name": "Review tools",
  "description": "Reviews changes before merge",
  "media": ["assets/screenshot-en.png"]
}
```

After (English default with localized screenshots):

```json
{
  "id": "review-tools",
  "name": "Review tools",
  "description": "Reviews changes before merge",
  "media": ["assets/screenshot-en.png"],
  "translations": {
    "zh-CN": {
      "name": "审查工具",
      "description": "在合并前审查改动",
      "media": ["assets/screenshot-zh-CN.png"]
    }
  }
}
```

