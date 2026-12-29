"""Plays the HTML5 game in a headless browser, like a player: it only sees pictures and only taps.

The game's time stands still between the actions (Playwright's fake clock), so a tester that thinks for a few seconds
doesn't miss the chicken that walked away meanwhile. The game itself isn't changed for this.
"""

import asyncio
import os
import time
from pathlib import Path

from playwright.async_api import async_playwright

WIDTH, HEIGHT = 768, 1024  # a tablet held upright
FRAME_MS = 16  # one frame of the fake clock
START_MS = 320  # the page's own time when the game starts loading
START = 1_750_000_000_000  # the fake clock's first moment (ms)
TITLE_SECONDS = 4  # game time after loading, before the first picture
QUIET_TICKS = 30  # this many frames without loading anything: the game has loaded
AFTER_TAP_SECONDS, AFTER_HOLD_SECONDS = 1.5, 0.5  # how long the game goes on before the next picture
CHROMIUM = "/opt/pw-browsers/chromium"  # Claude's cloud containers; elsewhere Playwright finds its own

# The same dice in every session with the same seed.
SEEDED_RANDOM = """(() => { let a = %d; Math.random = () => {
  a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; })()"""


# The game's code runs in a frame of its own, whose fake clock would jump to the end of a wait at once, while its pictures
# are drawn on the page's: it takes the page's time, which goes on frame by frame.
ONE_CLOCK = """if (window !== window.top) {
  Object.defineProperty(window, 'Date', {configurable: true, get: () => window.top.Date, set: () => {}});
  Object.defineProperty(window, 'performance', {configurable: true, get: () => window.top.performance, set: () => {}}); }"""


class Game:
    def __init__(self, url, seed=1, show=False):
        self.url, self.seed, self.show = url, seed, show
        self.errors = []  # what the browser says went wrong (a crash); the tester isn't told
        self.seconds = 0.0  # game time played
        self._requests = self._loading = 0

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
        self.page.on("request", self._request_started)
        self.page.on("requestfinished", self._request_ended)
        self.page.on("requestfailed", self._request_ended)
        await self.page.add_init_script(SEEDED_RANDOM % self.seed)
        await self.page.clock.install(time=START)
        await self.page.add_init_script(ONE_CLOCK)
        await self.page.clock.pause_at(START + 1000)  # later than the moments it takes to get here
        # frames come at whole 16 ms since the page opened, which took a few ms, never the same: on to the same moment,
        # with everything but the page itself held back till then, or the game would sometimes start on the way
        aligned = asyncio.Event()

        async def hold_back(route):
            if not route.request.is_navigation_request() or route.request.frame != self.page.main_frame:
                await aligned.wait()
            await route.continue_()

        await self.page.route("**/*", hold_back)
        await self.page.goto(self.url, wait_until="commit")
        opened = round(await self.page.evaluate("performance.now()"))
        await self.page.clock.run_for(START_MS - opened % START_MS)
        aligned.set()
        await self.page.wait_for_load_state()
        await self._load()
        await self.wait(TITLE_SECONDS)

    async def _load(self):
        """
        Goes on frame by frame, only while nothing is loading, so the game starts on the same frame however slow the
        network is: the same taps then give the same pictures (review.py and expert.py play sessions again).
        """
        deadline = time.monotonic() + 60
        quiet = 0
        while quiet < QUIET_TICKS or not await self.page.evaluate("!!document.querySelector('canvas')"):
            if time.monotonic() > deadline:
                raise RuntimeError(f"The game did not start at {self.url}: {self.errors}")
            started = self._requests
            await self.page.clock.run_for(FRAME_MS)
            await asyncio.sleep(0.1)  # what a frame started (decoding a picture) ends before the next one
            settled = started
            while self._loading or self._requests != settled:
                if time.monotonic() > deadline:
                    raise RuntimeError(f"Still loading {self.url}")
                settled = self._requests
                await asyncio.sleep(0.3)  # also the time a picture takes to decode after it has come
            quiet = quiet + 1 if self._requests == started else 0

    def _request_started(self, _request):
        self._requests += 1
        self._loading += 1

    def _request_ended(self, _request):
        self._loading -= 1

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

    async def perform(self, action):
        """One action as written down in session.json: {"do": "tap", "x": 10, "y": 20}."""
        if action["do"] == "tap":
            await self.tap(action["x"], action["y"])
            await self.wait(AFTER_TAP_SECONDS)
        elif action["do"] == "hold":
            await self.tap(action["x"], action["y"], hold=action["seconds"])
            await self.wait(AFTER_HOLD_SECONDS)
        elif action["do"] == "wait":
            await self.wait(action["seconds"])

    async def picture(self, path: Path):
        return await self.page.screenshot(path=path)

    async def stop(self):
        await self._browser.close()
        await self._playwright.stop()
