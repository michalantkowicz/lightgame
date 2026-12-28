"""Plays the HTML5 game in a headless browser, like a player: it only sees pictures and only taps.

The game's time stands still between the actions (Playwright's fake clock), so a tester that thinks for a few seconds
doesn't miss the chicken that walked away meanwhile. The game itself isn't changed for this.
"""

import os
import time
from pathlib import Path

from playwright.async_api import async_playwright

WIDTH, HEIGHT = 768, 1024  # a tablet held upright
START = 1_750_000_000_000  # the fake clock's first moment (ms)
TITLE_SECONDS = 4  # game time after loading, before the first picture
CHROMIUM = "/opt/pw-browsers/chromium"  # Claude's cloud containers; elsewhere Playwright finds its own

# The same dice in every session with the same seed.
SEEDED_RANDOM = """(() => { let a = %d; Math.random = () => {
  a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; })()"""


class Game:
    def __init__(self, url, seed=1, show=False):
        self.url, self.seed, self.show = url, seed, show
        self.errors = []  # what the browser says went wrong (a crash); the tester isn't told
        self.seconds = 0.0  # game time played

    async def start(self):
        self._playwright = await async_playwright().start()
        options = {"headless": not self.show, "args": ["--use-gl=angle", "--use-angle=swiftshader",
                                                       "--enable-unsafe-swiftshader"]}
        if os.path.exists(CHROMIUM):
            options["executable_path"] = CHROMIUM
        self._browser = await self._playwright.chromium.launch(**options)
        self.page = await self._browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        self.page.on("pageerror", lambda error: self._error(str(error)))
        self.page.on("console", lambda message: message.type == "error" and self._error(message.text))
        await self.page.add_init_script(SEEDED_RANDOM % self.seed)
        await self.page.clock.install(time=START)
        await self.page.clock.pause_at(START + 1)
        await self.page.goto(self.url)
        deadline = time.monotonic() + 60
        while not await self.page.evaluate("!!document.querySelector('canvas')"):
            if time.monotonic() > deadline:
                raise RuntimeError(f"The game did not start at {self.url}: {self.errors}")
            await self.page.clock.run_for(50)
            await self.page.wait_for_load_state()
        await self.wait(TITLE_SECONDS)

    def _error(self, text):
        if len(self.errors) < 20:
            self.errors.append({"gameSeconds": round(self.seconds, 1), "text": text[:500]})

    async def wait(self, seconds):
        await self.page.clock.run_for(round(seconds * 1000))
        self.seconds += seconds

    async def tap(self, x, y, hold=0.08):
        await self.page.mouse.move(x, y)
        await self.page.mouse.down()
        await self.wait(hold)
        await self.page.mouse.up()

    async def picture(self, path: Path):
        return await self.page.screenshot(path=path)

    async def stop(self):
        await self._browser.close()
        await self._playwright.stop()
