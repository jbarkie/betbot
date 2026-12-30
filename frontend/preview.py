"""Package the fixture-only Angular preview as one offline file."""
from pathlib import Path

root = Path(__file__).parent / "dist/preview"
browser = root / "browser"
html = ['<!doctype html><html lang="en" data-theme="light"><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        '<title>BetBot matchup preview</title>',
        '<style>', (browser / "styles.css").read_text(), '</style><body><app-root></app-root>']
for name in ("polyfills.js", "main.js"):
    code = (browser / name).read_text().replace("</script", r"<\/script")
    html.extend(['<script type="module">', code, '</script>'])
html.extend(['</body></html>', '<!--', (root / "3rdpartylicenses.txt").read_text().replace("--", "- -"), '-->'])
(root / "review.html").write_text("\n".join(html))
