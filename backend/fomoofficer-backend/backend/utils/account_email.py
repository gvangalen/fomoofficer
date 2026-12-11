"""Presentation only: the account service owns all links, tokens and expiry rules."""

from html import escape

_BRAND_ICON = "https://fomoofficer.com/fomoofficer-icon-48.png"

_ACTIONS = {
    "verify": {"nl": "Bevestig je e-mailadres", "en": "Verify your email address", "de": "E-Mail-Adresse bestätigen"},
    "reset": {"nl": "Stel een nieuw wachtwoord in", "en": "Set a new password", "de": "Neues Passwort festlegen"},
}


def render_account_email(*, kind: str, locale: str, subject: str, body: str, action_url: str) -> str:
    """Render the localized plaintext copy as HTML, replacing the URL line with one button."""
    actions = _ACTIONS[kind]
    lang = locale if locale in actions else "nl"
    action = escape(actions[lang])
    title = escape(subject)
    href = escape(action_url, quote=True)
    before, _, after = body.partition(f"\n{action_url}\n\n")

    def paragraphs(copy: str) -> str:
        return "".join(
            '<p style="margin:0 0 16px;line-height:1.55;">'
            + "<br>".join(escape(line) for line in paragraph.splitlines())
            + "</p>"
            for paragraph in copy.strip().split("\n\n")
            if paragraph.strip()
        )

    return f"""<!doctype html>
<html lang="{lang}">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title></head>
<body style="margin:0;background:#f3f6fb;color:#111827;font:16px Arial,sans-serif;">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#f3f6fb;">
<tr><td align="center" style="padding:24px 12px;">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:560px;background:#ffffff;border:1px solid #e7ebf2;border-radius:16px;">
<tr><td style="padding:24px;">
  <table role="presentation" cellspacing="0" cellpadding="0" style="margin-bottom:24px;">
    <tr>
      <td><img src="{_BRAND_ICON}" width="28" height="28" alt="" style="display:block;border:0;border-radius:6px;"></td>
      <td style="padding-left:10px;font-size:16px;font-weight:bold;">FOMO Officer</td>
    </tr>
  </table>
  <h1 style="margin:0 0 16px;font-size:25px;line-height:1.25;">{title}</h1>
  {paragraphs(before)}
  <table role="presentation" cellspacing="0" cellpadding="0" style="margin:4px 0 24px;">
    <tr><td bgcolor="#2359d9" style="border-radius:8px;mso-padding-alt:13px 20px;">
      <a href="{href}" style="display:inline-block;padding:13px 20px;color:#ffffff;background:#2359d9;border-radius:8px;text-decoration:none;font-weight:bold;mso-padding-alt:0;">{action}</a>
    </td></tr>
  </table>
  <div style="font-size:14px;color:#475569;">{paragraphs(after)}</div>
</td></tr>
</table>
</td></tr>
</table>
</body></html>"""
