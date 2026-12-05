"""The login test. The locators below are written for the ORIGINAL page (v1_original).

Different locator styles are used on purpose, like in real projects (id, name, class, text),
so that different kinds of page changes break different steps.
"""

LOCATORS = {
    "username": "form .row > input[name='username']",   # structure + name
    "password": ".form-input[type='password']",           # CSS class
    "login_button": "#login-btn",                          # id
    "forgot": "text=Forgot password?",                     # visible text
}
DEMO_USER, DEMO_PASS = "demo_user", "Demo#12345"   # synthetic values, not real credentials


def login_flow(h):
    h.fill("username", LOCATORS["username"], DEMO_USER)
    h.fill("password", LOCATORS["password"], DEMO_PASS)
    h.click("login_button", LOCATORS["login_button"])
    assert f"Welcome, {DEMO_USER}" in h.text_of("#message"), "login message not shown"
    h.click("forgot", LOCATORS["forgot"])
