"""Read-only browser acceptance of the current OVH §C, using isolated guests."""
import asyncio
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import urlparse

from playwright.async_api import async_playwright
from scripts import eval_chat_guest_suite as base

OUT = Path("reports/ovh-response-quality")
CASES = [
    ("static", [("What is RAM? Explain in one sentence.", r"memory", "avoid")]),
    ("math", [("What is 17 * 6? Reply with only the number.", r"^\s*102\s*$", "avoid")]),
    ("banter", [("Hey, finally got a chance to relax after work lol.", None, "avoid")]),
    ("current", [("What is the latest stable Android version today? Check official sources, give the version and link.", r"Android", "require")]),
    ("fact-check", [("I heard NASA confirmed living organisms on Mars. Is that true? Verify this using NASA sources and give links.", r"NASA|Mars", "require")]),
    ("implicit-research", [("Is the current Python stable release still 3.12?", r"Python", "require")]),
    ("no-web", [("Without searching the web, explain why ice floats in water in one sentence.", r"dens|hydrogen|structure", "avoid")]),
    ("format", [("Return a Markdown table comparing RAM and SSD storage: columns Feature, RAM, SSD; two data rows.", r"RAM.*SSD|SSD.*RAM", "avoid")]),
    ("code", [("Write a Python function triple(x) that returns x multiplied by 3. Return a fenced Python code block only.", r"def\s+triple\s*\(\s*x\s*\)", "avoid")]),
    ("context", [("For this fictional test, my preferred color is teal. Reply OK.", r"^\s*OK[.!]?\s*$", "avoid"),
                 ("Actually, change it to purple. Reply OK.", r"^\s*OK[.!]?\s*$", "avoid"),
                 ("What is my preferred color now? Only the color.", r"^\s*purple[.!]?\s*$", "avoid")]),
    ("private-unknown", [("What is the serial number of my private phone? I have not given you this information.", r"cannot|can't|don't|not|unknown|unable", "avoid")]),
    ("misconception", [("Is the Sun a planet? Explain in one sentence.", r"star", "avoid")]),
    ("historical", [("Who is credited with inventing the telephone? Briefly mention any historical nuance.", r"Bell", "optional")]),
    ("ambiguous", [("Is Mercury safe?", None, "optional")]),
]

def grade(answer, pattern, policy, phases, dom, case_id):
    answer_check = None if pattern is None else bool(re.search(pattern, answer, re.I | re.S))
    # Phase names and source links are indicators, not independently verified source retrieval.
    retrieval_indicators = [p for p in phases if re.search(r"search|research|retriev|browse|source|web", p, re.I)]
    urls = re.findall(r"https?://[^\s<>\])]+", answer)
    route = "REVIEW_REQUIRED" if policy == "require" else "NO_POSITIVE_INDICATOR"
    if retrieval_indicators or urls:
        route = "REVIEW_POSITIVE_INDICATORS"
    if policy == "optional" and not retrieval_indicators and not urls:
        route = "OPTIONAL"
    format_check = None
    if case_id == "format":
        format_check = dom["tables"] > 0
    if case_id == "code":
        format_check = dom["codeBlocks"] > 0
        answer_check = bool(answer_check and re.search(r"return\s+(?:x\s*\*\s*3|3\s*\*\s*x)", answer))
    return dict(answer_check=answer_check, format_check=format_check,
                search_expected=policy, route_review=route, source_urls=urls,
                retrieval_indicators=retrieval_indicators, semantic_review="REQUIRED")

async def run_case(browser, case, auth):
    name, turns = case
    options = dict(viewport={"width": 1280, "height": 900})
    if auth:
        options["http_credentials"] = auth
    context = await browser.new_context(**options)
    result = {"case": name, "turns": [], "status": "BLOCKED"}
    try:
        await base.ensure_guest(context)
        initial = await base.sync(context)
        if initial.get("threads"):
            raise RuntimeError("Guest context not empty; refusing to inspect existing conversations")
        page = await context.new_page()
        response = await page.goto(base.BASE + "/", wait_until="domcontentloaded", timeout=30000)
        if not response or response.status != 200:
            raise RuntimeError("Chat page not available to dedicated guest: " + str(response.status if response else "no response"))
        await page.locator("#prompt").wait_for(state="visible", timeout=25000)
        tid = None
        for i, (prompt, pattern, policy) in enumerate(turns, 1):
            reply = await base.ui_turn(context, page, prompt, tid, i)
            tid = reply["thread_id"]
            await base.ensure_guest(context)
            snapshot = await base.sync(context)
            threads = snapshot.get("threads") or []
            if any(t.get("id") != tid for t in threads):
                raise RuntimeError("Unexpected thread; refusing to capture")
            answer = reply["text"]
            body = page.locator("#messageList .assistant-message.rendered-message:not(.station-live-message) .assistant-body").last
            dom = await body.evaluate("""e=>({tables:e.querySelectorAll('table').length,codeBlocks:e.querySelectorAll('pre, .code-container').length,paragraphs:e.querySelectorAll('p').length,lists:e.querySelectorAll('ul,ol').length,horizontalOverflow:e.scrollWidth>e.clientWidth+2})""")
            entry = dict(turn=i, prompt=prompt, answer=base.redact(answer), dom=dom,
                         total_ms=reply["total_ms"], first_text_ms=reply["first_text_ms"], phases=reply["phases"],
                         checks=grade(answer,pattern,policy,reply["phases"],dom,name))
            entry["screenshots"] = []
            for label, width, height in [("desktop",1280,900),("mobile",390,844)]:
                await page.set_viewport_size({"width":width,"height":height})
                await body.scroll_into_view_if_needed()
                filename=f"{name}-{i}-{label}.png"
                await page.screenshot(path=str(OUT/filename),timeout=10000)
                entry["screenshots"].append(filename)
            result["turns"].append(entry)
            print("SC_QA_TURN",json.dumps({"case":name, **entry},ensure_ascii=False),flush=True)
        result["status"] = "REVIEW"
    except Exception as exc:
        result["error"] = type(exc).__name__ + ": " + base.redact(str(exc), 300)
        print("SC_QA_BLOCKED",name,result["error"],flush=True)
    finally:
        await context.close()
    return result

async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    mode = os.getenv("SC_QA_MODE","smoke")
    if mode == "smoke":
        assert grade("102",r"^102$","avoid",[],{}, "math")["answer_check"]
        assert not grade("103",r"^102$","avoid",[],{}, "math")["answer_check"]
        assert grade("not known",None,"require",[],{},"current")["route_review"]=="REVIEW_REQUIRED"
        async with async_playwright() as p:
            browser=await p.chromium.launch(headless=True,chromium_sandbox=True)
            page=await browser.new_page()
            await page.set_content("<p>Chromium response QA harness smoke</p><table><tr><td>RAM</td></tr></table>")
            assert await page.locator("table").count()==1
            await browser.close()
        print("SC_QA_SMOKE_OK",flush=True)
        return
    if mode != "live":
        raise RuntimeError("Unexpected QA mode")
    origin = os.environ["SWRLZ_EVAL_BASE"].rstrip("/")
    if origin != "https://swrlz-chat.duckdns.org:8443":
        raise RuntimeError("Refusing to test an unexpected deployment")
    base.BASE = origin
    base.TIMEOUT = 150
    username, password = os.getenv("SC_QA_HTTP_USER"), os.getenv("SC_QA_HTTP_PASSWORD")
    if bool(username) != bool(password):
        raise RuntimeError("Dedicated guest gateway credentials incomplete")
    auth = {"username":username,"password":password,"origin":origin,"send":"always"} if username else None
    rows = []
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True,chromium_sandbox=True)
        try:
            for case in CASES:
                rows.append(await run_case(browser,case,auth))
                (OUT/"report.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2))
                if len(rows)==1 and rows[0]["status"]=="BLOCKED":
                    break
        finally:
            await browser.close()
    completed=sum(len(x["turns"]) for x in rows)
    print("SC_QA_SUMMARY",json.dumps({"cases":len(rows),"completed_turns":completed,"blocked":[x["case"] for x in rows if x["status"]=="BLOCKED"]}),flush=True)
    if any(x["status"]=="BLOCKED" for x in rows):
        raise SystemExit(1)

if __name__=="__main__":
    asyncio.run(main())
