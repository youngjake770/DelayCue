import os, subprocess,sys,time,urllib.request
from contextlib import contextmanager
from playwright.sync_api import sync_playwright
from delaycue.api import ORIGIN

@contextmanager
def live():
    service=subprocess.Popen([sys.executable,'-m','delaycue','serve'])
    try:
        for _ in range(100):
            try:
                with urllib.request.urlopen(ORIGIN+"/api/health",timeout=2) as r:
                    if r.status==200:break
            except OSError:time.sleep(.1)
        else:raise RuntimeError("Loopback health unavailable")
        with sync_playwright() as runner:
            browser=runner.chromium.launch(executable_path="/usr/lib/chromium/chromium",headless=True,args=["--disable-background-networking","--disable-default-apps","--disable-sync","--disable-component-update","--no-first-run"])
            try:yield browser
            finally:browser.close()
    finally:
        service.terminate()
        service.wait(timeout=10)
