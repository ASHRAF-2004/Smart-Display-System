"""Real Chromium smoke verification for the TV, channels and visibility, without internet access."""
from __future__ import annotations
import json
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
ARTIFACTS.mkdir(exist_ok=True)
GOOGLE_SIGN_IN = "https://accounts.google.com/gsi/client"

APPEARANCE_PROBLEMS = """async language => {
    await document.fonts.ready;
    const problems = [], faces = [...document.fonts];
    const loaded = new Set(faces.filter(f => f.status === 'loaded').map(f => f.family.replaceAll('"', '')));
    for (const family of ['Plus Jakarta Sans', 'Smart Display Icons Solid', ...(language === 'ar' ? ['Cairo'] : [])])
        if (!loaded.has(family)) problems.push('font not loaded: ' + family);
    for (const icon of document.querySelectorAll('i[class*="fa-"]'))
        if (getComputedStyle(icon, '::before').content === 'none') problems.push('icon missing: ' + icon.className);
    if (getComputedStyle(document.getElementById('app-main')).maxWidth !== '1280px') problems.push('Tailwind styles missing');
    if (document.documentElement.scrollWidth > window.innerWidth) problems.push('horizontal overflow');
    return problems;
}"""


def open_page(browser, url: str, width: int, height: int):
    """Open a page that can reach only this server; return it with its list of failures."""
    page = browser.new_page(viewport={"width": width, "height": height})
    failures = []
    page.route(lambda target: not target.startswith(url), lambda route: route.abort())
    page.on("requestfailed", lambda request: None if request.url == GOOGLE_SIGN_IN
            else failures.append(f"{request.url}: {request.failure}"))
    page.on("response", lambda response: failures.append(f"{response.url}: HTTP {response.status}")
            if response.status >= 400 else None)
    page.on("pageerror", lambda error: failures.append(str(error)))
    return page, failures


def check_appearance(browser, url: str) -> None:
    for width, height in ((320, 700), (1440, 900), (1920, 1080)):
        page, failures = open_page(browser, url, width, height)
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_selector(".tv-card[data-task-id]", timeout=12000)
        for language in ("en", "ar", "ms"):
            for theme in ("dark", "light"):
                page.evaluate("([language, theme]) => { setLanguage(language); applyTheme(theme); }",
                              [language, theme])
                for view in ("tv", "about", "admin"):
                    if view == "about":
                        page.locator("#about-open").click()
                    else:
                        page.evaluate("view => switchView(view)", view)
                    if view == "admin":
                        page.get_by_text("Google sign-in could not load").wait_for(timeout=5000)
                    name = f"{width}-{language}-{theme}-{view}"
                    problems = page.evaluate(APPEARANCE_PROBLEMS, language) + failures
                    page.screenshot(path=str(ARTIFACTS / f"offline-{name}.png"), full_page=view != "about")
                    if problems:
                        raise AssertionError(f"{name}: {problems}")
                    if view == "about":
                        page.locator("#about-close").click()
        page.close()


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="smartdisplay-browser-") as temp:
        workspace = Path(temp)
        for filename in ("app.py", "security.py", "index.html", "upgrade.js", "upgrade.css"):
            shutil.copy2(ROOT / filename, workspace / filename)
        shutil.copytree(ROOT / "assets", workspace / "assets")
        (workspace / "scripts").mkdir()
        shutil.copy2(ROOT / "scripts/first_run.py", workspace / "scripts/first_run.py")
        subprocess.run([sys.executable, str(workspace / "scripts/first_run.py"),
                        "--site-name", "Demo Display", "--timezone", "America/New_York",
                        "--google-client-id", "123-test.apps.googleusercontent.com"],
                       check=True, cwd=workspace, capture_output=True)
        now = datetime.now(timezone.utc)
        start = (now - timedelta(days=1)).isoformat()
        end = (now + timedelta(days=1)).isoformat()
        future = (now + timedelta(days=2)).isoformat()
        expired = (now - timedelta(days=2)).isoformat()
        records = [
            ("General active", "general", start, end),
            ("Lobby active", "lobby", start, end),
            ("Not started", "general", future, None),
            ("Already expired", "general", None, expired),
        ]
        with closing(sqlite3.connect(workspace / ".data/smartdisplay.db")) as conn, conn:
            for title, channel, visible_from, visible_until in records:
                conn.execute("""INSERT INTO tasks
                    (day,title,dept,priority,task_time,description,image_url,status,
                     created_at,updated_at,version,deadline_utc,visible_from_utc,
                     visible_until_utc,channel)
                    VALUES ('Monday',?,'General','Normal','','','','pending',
                            ?,?,1,?,?,?,?)""",
                    (title, now.isoformat(), now.isoformat(), future,
                     visible_from, visible_until, channel))

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        process = subprocess.Popen([sys.executable, str(workspace / "app.py"),
                                    "--port", str(port)], cwd=workspace,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(80):
                if process.poll() is not None:
                    raise RuntimeError("Server crashed")
                try:
                    with urllib.request.urlopen(url + "/api/health", timeout=1):
                        break
                except OSError:
                    time.sleep(.15)
            else:
                raise RuntimeError("Server did not become ready")

            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                try:
                    for channel, expected, absent in [
                        ("general", "General active", ["Lobby active", "Not started", "Already expired"]),
                        ("lobby", "Lobby active", ["General active", "Not started", "Already expired"]),
                    ]:
                        page, failures = open_page(browser, url, 1440, 900)
                        page.goto(url + "/?channel=" + channel, wait_until="domcontentloaded")
                        try:
                            page.wait_for_function(
                                "(s)=>document.querySelector('#tv-tasks-container')?.textContent.includes(s)",
                                arg=expected, timeout=12000)
                        except Exception:
                            print("BROWSER DIAGNOSTICS", json.dumps({
                                "url": page.url,
                                "title": page.title(),
                                "failures": failures,
                                "pageState": page.evaluate("""() => ({
                                    currentView: typeof currentView !== 'undefined' ? currentView : 'undefined',
                                    selectedDay: typeof selectedOperationalDay !== 'undefined' ? selectedOperationalDay : 'undefined',
                                    timezone: window.displayTimeZone,
                                    taskText: document.querySelector('#tv-tasks-container')?.innerText?.slice(0,1800),
                                    taskCount: Object.keys(typeof tasksData !== 'undefined' ? tasksData : {}).length,
                                    stateVersion: typeof stateVersion !== 'undefined' ? stateVersion : 'undefined'
                                })"""),
                            }, indent=2), flush=True)
                            page.screenshot(path=str(ARTIFACTS / f"debug-{channel}.png"), full_page=True)
                            raise
                        actual = page.locator("#tv-tasks-container").inner_text()
                        if expected not in actual or any(value in actual for value in absent):
                            raise AssertionError(f"Channel {channel} incorrect: {actual}")
                        page.wait_for_function("window.displayTimeZone==='America/New_York'",
                                               timeout=10000)
                        if page.title() != "Demo Display":
                            raise AssertionError("Configured site title not applied")
                        page.screenshot(path=str(ARTIFACTS / f"screen-{channel}.png"), full_page=True)
                        if failures:
                            raise AssertionError(f"Failed requests or JavaScript errors: {failures}")
                        page.close()

                    page, _ = open_page(browser, url, 1440, 900)
                    page.goto(url, wait_until="domcontentloaded")
                    page.wait_for_function("document.title==='Demo Display'", timeout=12000)
                    for language in ("ar", "ms", "en"):
                        page.evaluate("code => setLanguage(code)", language)
                        if page.locator("#txt-app-title").inner_text() != "Demo Display":
                            raise AssertionError(f"Site name lost after switching to {language}")
                    page.locator("#about-open").click()
                    page.wait_for_function(
                        "/^0\\.\\d+\\.\\d+$/.test(document.querySelector('#about-version').textContent)", timeout=5000)
                    if not page.evaluate("document.querySelector('.about-brand img').naturalWidth"):
                        raise AssertionError("About logo did not load")
                    page.screenshot(path=str(ARTIFACTS / "about.png"))
                    page.locator("#about-close").click()
                    if page.locator("#about-dialog").is_visible():
                        raise AssertionError("About window did not close")
                    page.close()

                    mobile, _ = open_page(browser, url, 390, 844)
                    mobile.goto(url + "/?channel=general", wait_until="domcontentloaded")
                    mobile.wait_for_function(
                        "()=>document.querySelector('#tv-tasks-container')?.textContent.includes('General active')",
                        timeout=25000)
                    if mobile.evaluate("document.documentElement.scrollWidth > window.innerWidth"):
                        raise AssertionError("Horizontal overflow on mobile")
                    mobile.screenshot(path=str(ARTIFACTS / "mobile.png"), full_page=True)
                    mobile.close()

                    check_appearance(browser, url)
                finally:
                    browser.close()
            print("BROWSER ACCEPTANCE PASS: two channels, visibility windows, title, languages, About, timezone, mobile, "
                  "appearance without internet access")
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


if __name__ == "__main__":
    main()
