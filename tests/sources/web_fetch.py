"""Bounded backoff for live HTTPS evidence. No cached fallback on failure."""
import json
import re
import subprocess
import time


def public_document(command, fetch=subprocess.check_output, pause=time.sleep):
    for attempt in range(6):
        try:
            return fetch(command, stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as error:
            lines = (error.stderr or b'').strip().splitlines()
            if (attempt == 5 or error.returncode != 22 or not lines
                    or not re.search(rb'returned error: (502|503|504)$', lines[-1])):
                raise
            pause(3 * 2**attempt)


def parse_public_json(data, refresh):
    """Retry a missing JSON response once. Never substitute a different value."""
    try:
        return json.loads(data)
    except json.JSONDecodeError:
        return json.loads(refresh())


def static_account_terms(document):
    # Exclude explicit HTML and inline hiding, including in archived evidence.
    # This is not a CSS renderer. Only the live browser path computes layout.
    hidden = re.compile(r'(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden)\s*(?:!important\s*)?(?:;|$)',re.I)
    for node in document.xpath('descendant-or-self::*[@style or @hidden or self::template or self::script or self::style or self::svg]'):
        if (node.tag in ('template','script','style','svg') or 'hidden' in node.attrib
                or hidden.search(node.get('style',''))):
            if node is document:
                return ''
            node.drop_tree()
    return ' '.join(' '.join(document.itertext()).split())


def visible_terms(page):
    main = page.locator('main')
    main.wait_for(state='visible', timeout=20000)
    return ' '.join(main.inner_text().split())


def browser_document(url):
    """Use normal TLS verification and an isolated, temporary browser profile."""
    import os
    from pathlib import Path
    import shutil
    import tempfile
    from playwright.sync_api import sync_playwright

    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        env = os.environ.copy()
        # On managed workstations Chromium's NSS store may lack the system proxy CA.
        # Use the environment's certificate in this process only, never touch the user's store.
        if env.get('CODEX_PROXY_CERT') and shutil.which('certutil'):
            directory = Path(tmp)/'.pki/nssdb'
            directory.mkdir(parents=True)
            tool = ['certutil','-d','sql:'+str(directory)]
            subprocess.run([*tool,'-N','--empty-password'],check=True)
            subprocess.run([*tool,'-A','-n','Environment CA','-t','C,,','-i',env['CODEX_PROXY_CERT']],check=True)
            env['HOME'] = tmp
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'),env=env)
        try:
            page = browser.new_page()
            documents = []
            def capture(response):
                if response.request.is_navigation_request() and response.frame == page.main_frame:
                    documents.append(response)
            page.on('response',capture)
            page.goto(url,wait_until='domcontentloaded',timeout=38000)
            def check_address():
                if (not documents or documents[-1].url != url or page.url != url
                        or documents[-1].status != 200):
                    raise ValueError('Unexpected document address or HTTP status')
            check_address()
            try:
                body = visible_terms(page)
            finally:
                check_address()
            return page.url,documents[-1].status,body
        finally:
            browser.close()


def render_empty_page(url, raw, render=browser_document, pause=time.sleep):
    """Retry a script-only web page. Never replace changed or missing terms in a real response."""
    from lxml import html
    doc = html.fromstring(raw)
    if not doc.xpath('//script[@src]'):
        return None
    for node in doc.xpath('//style|//script|//svg'):
        node.drop_tree()
    if any(s.strip() for s in doc.itertext()):
        return None
    if not url.startswith('https://'):
        raise ValueError('HTTPS required')
    from playwright.sync_api import TimeoutError as BrowserTimeout
    for attempt in range(3):
        try:
            final,status,body = render(url)
            break
        except BrowserTimeout:
            if attempt == 2:
                raise
            pause(4 * 2**attempt)
    if final != url or status != 200 or not body.strip():
        raise ValueError('Empty, redirected or failed live document')
    return ' '.join(body.split())
