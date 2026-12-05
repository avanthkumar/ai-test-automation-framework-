"""Builds the small demo web application used for testing.

The page is a simple login form. Several VARIANTS change the page in controlled ways (new ids,
new classes, new text, moved or wrapped elements), like a developer would do in a new release.
Each element has a hidden data-truth label that is used ONLY to check afterwards whether the
framework picked the right element. The healing engine never uses it.
"""
from src.config import DEMO_DIR

BASE = {
    "ids": {"username": "username", "password": "password", "login_button": "login-btn", "forgot": "forgot"},
    "names": {"username": "username", "password": "password"},
    "classes": {"username": "form-input", "password": "form-input", "login_button": "btn btn-primary", "forgot": "link"},
    "text": {"login_button": "Log in", "forgot": "Forgot password?"},
    "placeholder": {"username": "Enter username", "password": "Enter password"},
}

_IDS2 = {"username": "user-field", "password": "pass-field", "login_button": "submit-action", "forgot": "reset-link"}
_CLS3 = {"username": "field-control", "password": "field-control", "login_button": "action action--main", "forgot": "text-link"}

VARIANTS = {
    "v1_original": {},
    "v2_ids_renamed": {"ids": _IDS2},
    "v3_classes_changed": {"classes": _CLS3},
    "v4_text_changed": {"text": {"login_button": "Sign in", "forgot": "Reset password"}},
    "v5_layout_moved": {"banner": True, "password_first": True},
    "v6_wrapped": {"wrap": True},
    "v7_combined": {"ids": _IDS2, "classes": _CLS3, "text": {"login_button": "Sign in", "forgot": "Reset password"},
                    "names": {"username": "login_user", "password": "login_pass"}, "wrap": True, "banner": True},
    "v8_button_removed": {"remove_login_button": True},
}


def _get(variant, key, name):
    return VARIANTS[variant].get(key, BASE[key]).get(name, BASE[key].get(name, ""))


def render(variant):
    v = VARIANTS[variant]
    def g(key, name): return v.get(key, {}).get(name, BASE[key].get(name, ""))

    def field(name, label, input_type):
        inner = (f'<label>{label}</label>'
                 f'<input type="{input_type}" id="{g("ids", name)}" name="{g("names", name)}" class="{g("classes", name)}" '
                 f'placeholder="{g("placeholder", name)}" data-truth="{name}">')
        if v.get("wrap"):                      # a developer adds an extra container around the field
            inner = f'<div class="field-box">{inner}</div>'
        return f'<div class="row">{inner}</div>'

    fields = [field("username", "Username", "text"), field("password", "Password", "password")]
    if v.get("password_first"):
        fields.reverse()
    button = "" if v.get("remove_login_button") else (
        f'<button type="submit" id="{g("ids", "login_button")}" class="{g("classes", "login_button")}" '
        f'data-truth="login_button">{g("text", "login_button")}</button>')
    forgot = f'<a href="#" id="{g("ids", "forgot")}" class="{g("classes", "forgot")}" data-truth="forgot">{g("text", "forgot")}</a>'
    extra = '<button type="button" id="signup" class="outline" data-truth="signup">Create account</button>' if v.get("remove_login_button") else ""
    form = f'<form>{"".join(fields)}<div class="row actions">{button}{forgot}</div></form>'
    banner = '<div class="banner">Scheduled maintenance tonight at 22:00</div>' if v.get("banner") else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Customer Portal</title>
<style>
body{{font-family:Arial,sans-serif;background:#eef2f7;margin:0}} .card{{max-width:380px;margin:40px auto;background:#fff;padding:24px 28px;border-radius:10px;box-shadow:0 2px 8px #0002}}
.banner{{background:#ffe9a8;padding:12px;text-align:center}} .row{{margin:12px 0}} label{{display:block;font-size:13px;margin-bottom:4px}}
input{{width:100%;padding:8px;box-sizing:border-box}} button{{padding:9px 18px;border:0;border-radius:5px;background:#1f4e99;color:#fff;cursor:pointer}}
button.outline{{background:#fff;color:#1f4e99;border:1px solid #1f4e99}} a{{margin-left:14px;font-size:13px}} #message{{color:#146c2e;font-weight:bold}}
</style></head><body>{banner}<div class="card"><h2>Customer Portal</h2>{form}{extra}<p id="message"></p></div>
<script>
document.querySelector('form').addEventListener('submit', function(e){{
  e.preventDefault();
  var u = document.querySelector('[data-truth="username"]').value;
  document.getElementById('message').textContent = 'Welcome, ' + u;
}});
</script></body></html>"""


def make_demo_app():
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    for name in VARIANTS:
        (DEMO_DIR / f"{name}.html").write_text(render(name), encoding="utf-8")
    return DEMO_DIR


def page_url(variant):
    return (DEMO_DIR / f"{variant}.html").resolve().as_uri()


if __name__ == "__main__":
    print("Demo pages written to", make_demo_app())
