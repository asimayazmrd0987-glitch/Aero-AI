"""Each assistant controls only its own visible, temporary browser."""
import concurrent.futures, urllib.parse, re
import actions

enabled=False
pool=concurrent.futures.ThreadPoolExecutor(1)
pw=browser=page=None
def stop():
    global pw,browser,page
    try:
        if browser: browser.close()
    finally:
        if pw: pw.stop()
        pw=browser=page=None

def visit(url):
    global pw,browser,page
    from playwright.sync_api import sync_playwright
    if not browser or not browser.is_connected():
        if pw: stop()
        pw=sync_playwright().start()
        exe=actions.browser_path("chrome") or actions.browser_path("edge")
        if not exe: raise ValueError("Edge or Chrome is needed.")
        browser=pw.chromium.launch(executable_path=exe,headless=False,chromium_sandbox=True)
    if not page or page.is_closed():
        page=browser.new_page(accept_downloads=False,no_viewport=True)
    page.bring_to_front()
    try:
        response=page.goto(url,wait_until="commit",timeout=16000)
        if not response or response.status>=400:
            return "The site did not confirm the requested page. Check the browser."
        a,b=map(urllib.parse.urlsplit,(url,page.url))
        if (a.hostname!=b.hostname or a.path.rstrip('/').lower()!=b.path.rstrip('/').lower()
          or not set(urllib.parse.parse_qsl(a.query))<=set(urllib.parse.parse_qsl(b.query))):
            return "The website redirected the request. Check the browser."
        return "Verified"
    except Exception:
        return "I sent the address to the browser but couldn't verify that it loaded."

def interact(action):
    if not page or page.is_closed():return "Open YouTube through Aero first."
    page.bring_to_front()
    if urllib.parse.urlsplit(page.url).hostname not in ('www.youtube.com','www.google.com'):
        return "Finish any prompts in the browser first."
    if action in ('scroll down','scroll up'):
        page.mouse.wheel(0,650 if action.endswith('down') else -650)
        return "Sent a scroll to the Aero browser."
    if action=='go back':
        old=page.url
        page.go_back(timeout=10000,wait_until='commit')
        return "Went back." if page.url!=old else "No earlier page was confirmed."
    if urllib.parse.urlsplit(page.url).hostname!='www.youtube.com':return "Search YouTube first."
    if action in ('pause','resume'):
        video=page.locator('video').first
        video.evaluate("v => v.pause()" if action=='pause' else "v => v.play()",timeout=4000)
        return "Playback "+("paused." if action=="pause" else "resumed.") if video.evaluate("v=>v.paused")== (action=='pause') else "Check playback in your browser."
    selector='ytd-channel-renderer a[href^="/@"]' if action=='first channel' else 'ytd-video-renderer a#video-title'
    if '/@' in page.url and action=='first video':selector='ytd-rich-item-renderer a[href^="/watch"]'
    link=page.locator(selector).first.get_attribute('href',timeout=8000)
    if not re.fullmatch(r'/(@[\w.-]+|watch\?v=[\w-]+(?:&[\w=&.-]+)?)',link or ''):return "I couldn't confirm a matching result."
    res=visit('https://www.youtube.com'+link)
    return "Opened the "+action+"." if res=="Verified" else res

def run(target):
    try:
        return pool.submit(visit if target.startswith("https://") else interact,target).result(timeout=55)
    except Exception:
        if target.startswith('https://'):
            name=actions.browser(target)
            return "Sent the URL to "+name+". I couldn't verify the page."
        return "I couldn't verify that action. Check the Aero browser window and try again."
