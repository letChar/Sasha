"""Actual Chromium UI verification and tightly cropped screenshots."""
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1200, 'height': 900}, device_scale_factor=1.5)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto('http://127.0.0.1:5055')
    page.locator('#count').get_by_text('4', exact=True).wait_for()
    page.locator('main').screenshot(path='artifacts/screenshots/14.png')
    page.locator('#search').fill('Отрицательные')
    page.wait_for_function("document.querySelectorAll('#rows tr').length === 1")
    with page.expect_response(lambda response: '/api/preferences' in response.url):
        page.locator('#sort').select_option('asc')
    page.locator('#history-panel').screenshot(path='artifacts/screenshots/15.png')
    page.reload()
    page.wait_for_function("document.querySelector('#sort').value === 'asc'")
    page.locator('#user').select_option('2')
    page.wait_for_function("document.querySelector('#count').textContent === '0'")
    page.locator('#user').select_option('1')
    page.wait_for_function("document.querySelector('#count').textContent === '4'")
    page.locator('#matrix').fill('[[1],[2,3]]')
    page.get_by_role('button', name='Сохранить и обработать').click()
    page.locator('#message').get_by_text('Ошибка:', exact=False).wait_for()
    page.locator('#matrix').fill('[[1,2],[9,4]]')
    page.get_by_role('button', name='Сохранить и обработать').click()
    page.locator('#message').get_by_text('Результат:', exact=False).wait_for()
    assert not errors, errors
    page.set_viewport_size({'width': 390, 'height': 844})
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    # Restore seed data through real API after the form test.
    rows = page.request.get('http://127.0.0.1:5055/api/operations').json()
    mid = next(r['matrix_id'] for r in rows if r['title'] == 'Контрольная матрица')
    page.request.delete(f'http://127.0.0.1:5055/api/matrices/{mid}')
    Path('artifacts/ui_test.txt').write_text(
        'Chromium: initial history, search, saved sorting, profile isolation,\n'
        'invalid input, corrected form and result: PASS. JavaScript errors: 0.\n'
        'Redesigned plum/cream UI; 390px mobile viewport: no page overflow.\n', encoding='utf-8')
    print(Path('artifacts/ui_test.txt').read_text(encoding='utf-8'))
    browser.close()
