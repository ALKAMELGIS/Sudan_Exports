import sys,glob,os
from playwright.sync_api import sync_playwright
files=sys.argv[1:] or glob.glob('build/*.svg')
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for f in files:
        s=open(f).read();import re
        w=int(re.search(r'width="(\d+)"',s).group(1));h=int(re.search(r'height="(\d+)"',s).group(1))
        pg=b.new_page(viewport={'width':w,'height':h},device_scale_factor=2)
        pg.goto('file://'+f);pg.wait_for_timeout(300)
        out='paper/figures/'+os.path.basename(f)[:-4]+'.png';pg.screenshot(path=out);pg.close();print(out)
    b.close()
