"""Writes the pages from one shared frame. Run it after changing anything in pages/."""
import os, re
here = os.path.dirname(os.path.abspath(__file__))
FONT = '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Barlow:wght@400;500;600&display=swap">'
def build():
    for f in sorted(os.listdir(os.path.join(here, 'pages'))):
        t = open(os.path.join(here, 'pages', f), encoding='utf-8').read()
        title, desc = re.match(r'<!--(.*?)\|(.*?)-->', t).groups()
        t = t[t.index('-->') + 3:].lstrip()
        css, body, js = re.fullmatch(r'<style>(.*?)</style>(.*?)<script>(.*)</script>\s*', t, re.S).groups()
        page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title.strip()}</title>
<meta name="description" content="{desc.strip()}">
<meta property="og:title" content="{title.strip()}"><meta property="og:description" content="{desc.strip()}"><meta property="og:image" content="https://fugitives-guild.github.io/roster/assets/share.jpg"><meta name="twitter:card" content="summary_large_image">
{'<meta name="robots" content="noindex">' if f == 'recruit.html' else ''}<meta name="theme-color" content="#121214">
<link rel="icon" href="assets/icon.svg">
{FONT}
<link rel="stylesheet" href="site.css">
<style>{css}</style>
</head>
<body>
<header id="nav"></header>
{body.strip()}
<footer id="foot-site"></footer>
<script>for(const f of['data','guild'])document.write('<script src="'+f+'.js?'+Math.floor(Date.now()/3e5)+'"><\\/script>')</script>
<script src="config.js"></script>
<script src="site.js"></script>
<script>{js}</script>
</body>
</html>
'''
        open(os.path.join(here, f), 'w', encoding='utf-8', newline='\n').write(page)
        print('built', f, len(page) // 1024, 'KB')
if __name__ == '__main__': build()
