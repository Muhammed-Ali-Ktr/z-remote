import asyncio
from unittest.mock import patch
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright
from test_core import FakeInputController, FakeMouseDriver, RemoteServer, TouchpadEngine


async def main():
    mouse, kb = FakeMouseDriver(), FakeInputController()
    server = RemoteServer(input_ctrl=kb, touchpad=TouchpadEngine(driver=mouse))
    with patch("server.app.endpoint_volume", return_value=50), patch("server.libraries.open_library") as launch:
        async with TestServer(server.build_app()) as host, async_playwright() as pw:
            browser = await pw.chromium.launch()
            page = await browser.new_page(viewport={"width":360,"height":740},has_touch=True,is_mobile=True)
            page.set_default_timeout(4000)
            page.on("pageerror",lambda e: print("ERROR",e))
            await page.goto(str(host.make_url("/?pin="+server.auth.pin)))
            await page.wait_for_selector("#statusDot.online")
            assert (await page.locator("#touchpadArea").bounding_box())["height"] > 510
            session = await page.context.new_cdp_session(page)
            async def touch(kind, x=150):
                points=[] if kind=="End" else [{"x":x,"y":200}]
                await session.send("Input.dispatchTouchEvent", {"type":"touch"+kind,"touchPoints":points})
            await touch("Start")
            await page.wait_for_timeout(400)
            await touch("Move",200)
            await touch("End")
            await page.wait_for_timeout(80)
            assert mouse.moves and mouse.presses == mouse.releases == ["left"],mouse
            for _ in range(2):
                await page.touchscreen.tap(100,150)
            await page.wait_for_timeout(80)
            assert mouse.clicks and len(mouse.releases)==2,mouse
            await page.click("#modeNav [data-page=keyboard]")
            await page.fill("#kbInput","çağ")
            assert not kb.texts
            await page.click("#sendTextBtn")
            await page.select_option("#tab-keyboard select","live")
            await page.fill("#kbInput","ışık")
            await page.fill("#kbInput","ışı")
            await page.click("#modeNav [data-page=media]")
            for button in await page.locator("#mediaTools button").all():
                await button.click()
            await page.wait_for_timeout(100)
            assert kb.texts==["çağ","ışık"] and kb.keys==["backspace","left","right","page_up","page_down"], (kb.texts,kb.keys)
            assert launch.call_count==3
            await page.click("#modeNav [data-page=mic]")
            await page.click("#micToggle")
            assert "mobil" in await page.inner_text("#micStatus")
            await page.evaluate("window.ZMic={postMessage:cmd=>{if(cmd==='start')window.micData(btoa('a'.repeat(1920)))}}")
            with patch("sounddevice.query_devices",return_value=[dict(name="CABLE Input",index=1,max_output_channels=2)]), patch("sounddevice.RawOutputStream"):
                await page.click("#micToggle")
                await page.wait_for_selector("#micToggle.active")
                await page.wait_for_timeout(100)
                assert server.mic.blocks[0]==b"a"*1920
                await page.click("#micToggle")
                await page.wait_for_timeout(100)
                assert server.mic.owner is None
            await page.click("#modeNav [data-page=touchpad]")
            await page.locator("[data-btn=left]").tap()
            await page.wait_for_timeout(80)
            assert len(mouse.presses)==len(mouse.releases)==3 and len(mouse.clicks)==1,mouse
            await page.click("#back")
            await page.wait_for_timeout(200)
            await browser.close()
            print("PASS mobile controls")


if __name__ == "__main__":
    asyncio.run(main())
