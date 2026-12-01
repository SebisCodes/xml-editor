"""The problems above the code: the list of errors and notes, the exact place of each in the code.

Start the editor first (php -S 127.0.0.1:8103 -t src src/php/router.php), then:
    python3 tests/problems_test.py

  - each broken document lists its problems with "Line L, column C" and a plain message, several
    in one run, and the marks layer draws a wavy line under exactly the text of each problem; a
    click on a problem selects that text in the code;
  - a document with an error has no parsed document; ids used twice are notes;
  - the example document has no problem and no box;
  - the list is translated on the German page, and at 390 px the box fits the screen.
Needs Playwright for Python and Google Chrome.
"""
import os
import sys

from playwright.sync_api import sync_playwright

EDITOR_URL = os.environ.get('EDITOR_URL', 'http://127.0.0.1:8103/')
# (name, code, [(kind, place, message, underlined text)]) - the list in order.
CASES = [
    ('element left open', '<?xml version="1.0"?>\n<root>\n  <item>One\n  <item>Two</item>\n</root>\n', [
        ('err', 'Line 3, column 3', '<item> is not closed before </root> - add </item> first', '<item>')]),
    ('attributes', '<root>\n  <item id=1 name="a" name="b"/>\n</root>\n', [
        ('err', 'Line 2, column 12', 'The value of id needs quotes - write id="1"', '1'),
        ('err', 'Line 2, column 23', 'The attribute name is given twice in <item> - remove one', 'name')]),
    ('crossing tags and a second root', '<root>\n  <a><b>text</a></b>\n</root>\n<second/>\n', [
        ('err', 'Line 2, column 6', '<b> is not closed before </a> - add </b> first', '<b>'),
        ('err', 'Line 2, column 17', '</b> comes too late - move it in front of </a>', '</b>'),
        ('err', 'Line 4, column 1', '<second> is a second root element - an XML document has one root; wrap both in one element', '<second/>')]),
    ('references and names', '<root>\n  <a>Fish & chips &nosuch; &#xZZ;</a>\n  <1tag/>\n</root>\n', [
        ('err', 'Line 2, column 11', '& alone is not allowed - write &amp;', '&'),
        ('err', 'Line 2, column 19', '&nosuch; is an unknown entity - XML knows &lt; &gt; &amp; &quot; &apos;', '&nosuch;'),
        ('err', 'Line 2, column 28', '&#xZZ; is no valid character reference - write &#65; or &#x41;', '&#xZZ;'),
        ('err', 'Line 3, column 4', '"1tag" is not a valid XML name - names start with a letter or _ and have no spaces', '1tag')]),
    ('comment, prefix and a note', '<r>\n  <!-- a -- b -->\n  <x:y/>\n  <c id="k"/><d id="k"/>\n</r>\n', [
        ('err', 'Line 2, column 10', '-- is not allowed inside a comment - write - -', '--'),
        ('err', 'Line 3, column 4', 'The namespace prefix "x" is not declared - add xmlns:x="…"', 'x'),
        ('warn', 'Line 4, column 21', 'The id "k" is used twice', 'k')]),
]
GERMAN = ('<root>\n  <item id=1/>\n  <a>&nosuch;</a>\n</root>\n', ['Zeile 2, Spalte 12', 'Zeile 3, Spalte 6'])
results = []


def check_that(name, cond, info=''):
    """Record and print the result of one check.

    Args:
        name (str): what is checked.
        cond (object): the outcome; truthy passes.
        info (object): shown next to a failed check.

    Returns:
        None: the result goes into results.
    """
    results.append((name, bool(cond), info))
    print(('PASS ' if cond else 'FAIL ') + name + (('  -- ' + str(info)) if (info and not cond) else ''))


def open_editor(browser, query, width=1440):
    """Opens the editor and waits until it has read its document.

    Args:
        browser (Browser): the browser.
        query (str): the query string, e.g. "?lang=en".
        width (int): the width of the window.

    Returns:
        Page: the editor page.
    """
    page = browser.new_page(viewport={'width': width, 'height': 900})
    page.goto(EDITOR_URL + query, wait_until='load')
    page.wait_for_function('() => window.xmlEditor && xmlEditor.state.result')
    return page


def set_code(page, code):
    """Puts code into the editor and waits until it is read.

    Args:
        page (Page): the editor page.
        code (str): the code.

    Returns:
        None: the editor shows the code.
    """
    page.evaluate('code => xmlEditor.setCode(code)', code)
    page.wait_for_timeout(400)


def read_list(page):
    """Reads the problem list as the page shows it.

    Args:
        page (Page): the editor page.

    Returns:
        list[tuple[str, str, str]]: (kind class, place, message) of each problem.
    """
    return [tuple(item) for item in page.evaluate("""() => [...document.querySelectorAll('#code-error li')].map(item => [
        item.className, item.querySelector('.line-number').textContent, item.querySelector('.pr-row > span:last-child').textContent])""")]


def read_underlines(page):
    """Reads the wavy lines of the marks layer.

    Args:
        page (Page): the editor page.

    Returns:
        list[tuple[str, str]]: (class, underlined text) of each.
    """
    return [tuple(item) for item in page.evaluate("""() => [...document.querySelectorAll('#marks .underline')].map(line => [
        line.classList.contains('err') ? 'err' : 'warn', line.textContent])""")]


def check_cases(page):
    """Checks the list, the wavy lines and the selection of a click for every case.

    Args:
        page (Page): the editor page, in English.

    Returns:
        None: the results are recorded.
    """
    for name, code, expected in CASES:
        set_code(page, code)
        listed = read_list(page)
        check_that(f'{name}: the list', listed == [(kind, place, message) for kind, place, message, _ in expected], listed)
        check_that(f'{name}: the wavy lines', read_underlines(page) == [(kind, text) for kind, _, _, text in expected], read_underlines(page))
        has_error = any(kind == 'err' for kind, _, _, _ in expected)
        check_that(f'{name}: the parsed document {"is missing" if has_error else "is there"}', page.evaluate('!!xmlEditor.state.result.doc') != has_error)
        page.locator('#code-error [data-prob]').last.click()
        selected = page.evaluate("(() => { const field = document.querySelector('#code'); return field.value.slice(field.selectionStart, field.selectionEnd); })()")
        check_that(f'{name}: a click selects the exact text', selected == expected[-1][3], selected)


def check_example(page):
    """Checks the example document: no problem, no box.

    Args:
        page (Page): the editor page, in English.

    Returns:
        None: the results are recorded.
    """
    set_code(page, page.evaluate("async () => (await import('/js/samples.js')).START.code"))
    check_that('the example document has no problems', page.evaluate("document.querySelector('#code-error').hidden"))


def check_german_and_narrow(browser):
    """Checks the German list and the box at 390 px.

    Args:
        browser (Browser): the browser.

    Returns:
        None: the results are recorded.
    """
    page = open_editor(browser, 'de/', 390)
    page.evaluate("(document.querySelector('[data-pane=\"code\"]') || document.body).click()")
    set_code(page, GERMAN[0])
    page.wait_for_timeout(600)
    listed = read_list(page)
    check_that('German: the places', [place for _, place, _ in listed] == GERMAN[1], listed)
    check_that('German: the messages are translated', all(message and 'needs quotes' not in message and 'unknown entity' not in message for _, _, message in listed), listed)
    header = page.inner_text('#code-error .pr-header')
    check_that('German: the header is translated', 'Fehler' in header and 'Ausblenden' in header, header)
    fits = page.evaluate("(() => { const box = document.querySelector('#code-error'); const rect = box.getBoundingClientRect(); return rect.right <= innerWidth + 0.5 && document.documentElement.scrollWidth <= innerWidth; })()")
    check_that('390 px: the box fits the screen', fits)
    page.close()


def main():
    """Runs every check and prints the summary.

    Returns:
        None: exits with status 1 on a failure.
    """
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True)
        page = open_editor(browser, '?lang=en')
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        check_cases(page)
        check_example(page)
        check_german_and_narrow(browser)
        check_that('no script errors', not errors, errors)
        browser.close()
    failed = [name for name, passed, _ in results if not passed]
    print(f'\n{len(results) - len(failed)} passed, {len(failed)} failed')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
