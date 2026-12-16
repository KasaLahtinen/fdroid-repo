#!/usr/bin/env python3
"""Render a static neon-dark F-Droid repository landing page (index.html) from repo/index-v2.json."""

import argparse
import html
import io
import json
from pathlib import Path
from urllib.parse import quote

DEFAULT_DONATE_URL = "https://buymeacoffee.com/kasalahtinen"

_BMC_CUP_SVG = (
    '<svg viewBox="0 0 24 24" width="15" height="15" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round" aria-hidden="true">'
    '<path d="M17 8h1a4 4 0 1 1 0 8h-1"/>'
    '<path d="M3 8h14v9a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4Z"/>'
    '<line x1="6" x2="6" y1="2" y2="4"/>'
    '<line x1="10" x2="10" y1="2" y2="4"/>'
    '<line x1="14" x2="14" y1="2" y2="4"/>'
    "</svg>"
)


def _pick_first_url(val: object) -> str:
    """Extract the first non-empty URL string from a string or list metadata field."""
    if isinstance(val, str):
        return val.strip()
    if isinstance(val, list):
        for item in val:
            if isinstance(item, str) and item.strip():
                return item.strip()
    return ""


def _pick_localized(val: object, default: str = "") -> str:
    if isinstance(val, str):
        return val
    if isinstance(val, dict):
        if "en-US" in val and isinstance(val["en-US"], str):
            return val["en-US"]
        for v in val.values():
            if isinstance(v, str):
                return v
    return default


def _build_qr_svg(url: str) -> str:
    try:
        import qrcode
        import qrcode.image.svg

        qr = qrcode.QRCode(border=2, box_size=6)
        qr.add_data(url)
        qr.make(fit=True)
        img = qr.make_image(image_factory=qrcode.image.svg.SvgPathImage)
        buf = io.BytesIO()
        img.save(buf)
        return buf.getvalue().decode("utf-8")
    except ImportError:
        return '<div class="qr-fallback">Scan via F-Droid using the repo URL &amp; fingerprint below</div>'


def render_page(index_path: Path, out_path: Path, repo_url: str, fingerprint: str) -> None:
    data = json.loads(index_path.read_text(encoding="utf-8"))
    packages = data.get("packages", {})
    clean_fp = fingerprint.replace(":", "").strip().upper()
    fdroid_uri = f"fdroidrepos://{repo_url.removeprefix('https://').removeprefix('http://')}?fingerprint={quote(clean_fp)}"
    qr_svg = _build_qr_svg(fdroid_uri)

    cards_html: list[str] = []
    for pkg_id, pkg_obj in sorted(packages.items()):
        meta = pkg_obj.get("metadata", {})
        name = html.escape(_pick_localized(meta.get("name"), pkg_id))
        summary = html.escape(_pick_localized(meta.get("summary"), "Open-source Android release"))
        source_url = html.escape(str(meta.get("sourceCode", "")))
        website_url = html.escape(str(meta.get("webSite", "")))
        donate_url = html.escape(_pick_first_url(meta.get("donate")))

        icon_name = ""
        icon_obj = meta.get("icon")
        if isinstance(icon_obj, dict):
            loc_icon = icon_obj.get("en-US") or next(iter(icon_obj.values()), None)
            if isinstance(loc_icon, dict):
                icon_name = str(loc_icon.get("name", "")).lstrip("/")
        icon_html = (
            f'<img class="app-icon" src="repo/{html.escape(icon_name)}" alt="{name} icon">'
            if icon_name
            else ""
        )

        shots_html = ""
        shots_obj = meta.get("screenshots")
        if isinstance(shots_obj, dict):
            phone_obj = shots_obj.get("phone")
            if isinstance(phone_obj, dict):
                loc_shots = phone_obj.get("en-US") or next(iter(phone_obj.values()), None)
                if isinstance(loc_shots, list) and loc_shots:
                    thumbs: list[str] = []
                    for item in loc_shots[:8]:
                        if isinstance(item, dict) and item.get("name"):
                            s_path = "repo/" + str(item["name"]).lstrip("/")
                            s_esc = html.escape(s_path)
                            thumbs.append(
                                f'<a href="{s_esc}" target="_blank" rel="noopener">'
                                f'<img src="{s_esc}" alt="{name} screenshot" loading="lazy"></a>'
                            )
                    if thumbs:
                        shots_html = f'<div class="shots-strip">{"".join(thumbs)}</div>'

        versions = pkg_obj.get("versions", {})
        latest_ver = "—"
        latest_code = -1
        for ver_obj in versions.values():
            manifest = ver_obj.get("manifest", {})
            vc = int(manifest.get("versionCode", -1))
            if vc > latest_code:
                latest_code = vc
                latest_ver = str(manifest.get("versionName", "—"))
        source_link = (
            f'<a class="src-link" href="{source_url}" target="_blank" rel="noopener">Source</a>'
            if source_url
            else ""
        )
        web_link = (
            f'<a class="src-link" href="{website_url}" target="_blank" rel="noopener">Website</a>'
            if website_url
            else ""
        )
        donate_link = (
            f'<a class="bmc-link" href="{donate_url}" target="_blank" rel="noopener">'
            f"{_BMC_CUP_SVG}<span>Buy Me a Coffee</span></a>"
            if donate_url
            else ""
        )
        cards_html.append(
            f"""<article class="card">
  <div class="card-head">
    <div class="card-title">{icon_html}<h3>{name}</h3></div>
    <span class="badge">v{html.escape(latest_ver)}</span>
  </div>
  <p class="pkg-id">{html.escape(pkg_id)}</p>
  <p class="summary">{summary}</p>
  {shots_html}
  <div class="card-foot"><div class="card-links">{web_link}{source_link}</div>{donate_link}</div>
</article>"""
        )

    cards_block = "\n".join(cards_html) if cards_html else "<p>No packages published yet.</p>"
    page_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>nekrodomos.eu F-Droid Repository</title>
  <style>
    :root {{
      --bg: #08080f; --panel: #101325; --border: #253058;
      --accent: #38f2ff; --accent2: #ff3e7f; --text: #e8eeff; --muted: #8b96ba;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: radial-gradient(circle at top, #121734 0%, var(--bg) 60%);
      color: var(--text); line-height: 1.55; padding: 2rem 1rem 4rem;
    }}
    main {{ max-width: 860px; margin: 0 auto; }}
    h1 {{ margin: 0 0 .4rem; font-size: 2rem; color: var(--accent); letter-spacing: .04em; }}
    .lead {{ color: var(--muted); margin: 0 0 1.8rem; }}
    .setup {{
      display: grid; grid-template-columns: 1fr auto; gap: 1.5rem; align-items: center;
      background: var(--panel); border: 1px solid var(--border); border-radius: 16px; padding: 1.4rem;
    }}
    @media (max-width: 640px) {{ .setup {{ grid-template-columns: 1fr; }} }}
    .qr-box {{ background: #fff; padding: 10px; border-radius: 12px; width: fit-content; }}
    .qr-box svg {{ display: block; width: 168px; height: 168px; }}
    .qr-fallback {{ color: #111; font-size: .8rem; max-width: 168px; padding: .5rem; }}
    code {{
      display: block; background: #070913; border: 1px solid #1d2544; border-radius: 8px;
      padding: .55rem .75rem; margin: .35rem 0 .8rem; word-break: break-all; font-size: .86rem; color: #b7f9ff;
    }}
    .btn {{
      display: inline-block; background: transparent; color: var(--accent); border: 1.5px solid var(--accent);
      border-radius: 10px; padding: .55rem 1rem; text-decoration: none; font-weight: 600;
    }}
    .btn:hover {{ background: rgba(56, 242, 255, .12); }}
    h2 {{ margin: 2.2rem 0 1rem; font-size: 1.25rem; color: #fff; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 1rem; }}
    .card {{
      background: var(--panel); border: 1px solid var(--border); border-radius: 14px; padding: 1.1rem;
      display: flex; flex-direction: column; gap: .45rem;
    }}
    .card-head {{ display: flex; justify-content: space-between; align-items: center; gap: .5rem; }}
    .card-title {{ display: flex; align-items: center; gap: .6rem; min-width: 0; }}
    .app-icon {{ width: 36px; height: 36px; border-radius: 9px; border: 1px solid var(--border); flex-shrink: 0; }}
    .card-head h3 {{ margin: 0; font-size: 1.1rem; }}
    .shots-strip {{
      display: flex; gap: .45rem; overflow-x: auto; padding: .35rem 0; margin-top: .25rem;
      scrollbar-width: thin;
    }}
    .shots-strip img {{
      height: 150px; width: auto; border-radius: 10px; border: 1px solid #263158; display: block;
    }}
    .card-links {{ display: flex; gap: .8rem; align-items: center; }}
    .badge {{
      font-size: .78rem; padding: .15rem .5rem; border-radius: 999px;
      border: 1px solid var(--accent2); color: #ff9bbd;
    }}
    .pkg-id {{ margin: 0; font-family: monospace; font-size: .8rem; color: var(--muted); }}
    .summary {{ margin: .25rem 0 0; font-size: .92rem; color: #d6def7; }}
    .card-foot {{
      margin-top: auto; padding-top: .55rem;
      display: flex; align-items: center; justify-content: space-between; gap: .75rem; flex-wrap: wrap;
    }}
    .src-link {{ color: var(--accent); text-decoration: none; font-size: .86rem; }}
    .bmc-link {{
      display: inline-flex; align-items: center; gap: .4rem;
      background: #ffdd00; color: #111; border-radius: 999px;
      padding: .28rem .72rem; font-size: .8rem; font-weight: 700; text-decoration: none;
    }}
    .bmc-link:hover {{ filter: brightness(1.06); }}
    .site-foot {{
      margin-top: 2.6rem; padding-top: 1.4rem; border-top: 1px solid var(--border);
      display: flex; align-items: center; justify-content: space-between; gap: 1rem; flex-wrap: wrap;
      color: var(--muted); font-size: .86rem;
    }}
  </style>
</head>
<body>
  <main>
    <h1>nekrodomos.eu F-Droid Repository</h1>
    <p class="lead">Official signed open-source Android releases from nekrodomos.eu.</p>
    <section class="setup">
      <div>
        <strong>Repository URL</strong>
        <code>{html.escape(repo_url)}</code>
        <strong>Signing Certificate SHA-256 Fingerprint</strong>
        <code>{html.escape(clean_fp)}</code>
        <a class="btn" href="{html.escape(fdroid_uri)}">Add to F-Droid</a>
      </div>
      <div class="qr-box">{qr_svg}</div>
    </section>
    <h2>Available Apps ({len(packages)})</h2>
    <section class="grid">
      {cards_block}
    </section>
    <footer class="site-foot">
      <span>100% free, ad-free &amp; open-source Android builds.</span>
      <a class="bmc-link" href="{html.escape(DEFAULT_DONATE_URL)}" target="_blank" rel="noopener">{_BMC_CUP_SVG}<span>Buy Me a Coffee</span></a>
    </footer>
  </main>
</body>
</html>
"""
    out_path.write_text(page_html, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Render static F-Droid landing page from index-v2.json.")
    parser.add_argument("--index", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--repo-url", default="https://fdroid.nekrodomos.eu/repo")
    parser.add_argument("--fingerprint", required=True)
    args = parser.parse_args()

    render_page(args.index, args.output, args.repo_url, args.fingerprint)
    print(f"Rendered {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
