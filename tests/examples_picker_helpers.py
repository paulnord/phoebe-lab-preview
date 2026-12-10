"""Select a packaged example through the grouped picker in browser tests."""


def load_example(page, value=None, *, label=None):
    page.locator("#browse-examples").click()
    if label is not None:
        value = page.locator("#example-choice option").evaluate_all(
            "(options, label) => options.find(item=>item.textContent===label)?.value", label)
    if value is not None:
        radio = page.locator(f'#examples-dialog input[value="{value}"]')
        # Opening disclosure ancestors here keeps older tests focused on their
        # model behavior. The dedicated picker test clicks the disclosures.
        radio.evaluate("""el=>{for(let p=el.parentElement;p;p=p.parentElement)
          if(p.tagName==='DETAILS')p.open=true}""")
        radio.check()
    page.locator("#example-button").click()
