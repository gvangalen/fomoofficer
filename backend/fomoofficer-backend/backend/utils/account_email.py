"""Render account email presentation; the account service owns links and expiry."""

from html import escape

_BRAND_ICON = "https://fomoofficer.com/fomoofficer-icon-48.png"

_COPY = {
    "verify": {
        "nl": ("Accountbevestiging", "Bevestig je e-mailadres", "Kies je wachtwoord en bevestig je e-mailadres om je FOMO Officer-account te activeren.", "Bevestig mijn e-mailadres"),
        "en": ("Account confirmation", "Verify your email address", "Choose a password and verify your email address to activate your FOMO Officer account.", "Verify my email address"),
        "de": ("Kontobestätigung", "Bestätige deine E-Mail-Adresse", "Wähle ein Passwort und bestätige deine E-Mail-Adresse, um dein FOMO-Officer-Konto zu aktivieren.", "Meine E-Mail-Adresse bestätigen"),
    },
    "reset": {
        "nl": ("Wachtwoordreset", "Stel een nieuw wachtwoord in", "Je hebt gevraagd om je wachtwoord opnieuw in te stellen. Kies een nieuw wachtwoord voor je FOMO Officer-account.", "Stel mijn wachtwoord opnieuw in"),
        "en": ("Password reset", "Set a new password", "You requested a password reset. Choose a new password for your FOMO Officer account.", "Reset my password"),
        "de": ("Passwort zurücksetzen", "Lege ein neues Passwort fest", "Du hast das Zurücksetzen deines Passworts angefordert. Wähle ein neues Passwort für dein FOMO-Officer-Konto.", "Mein Passwort zurücksetzen"),
    },
}
_COMMON = {
    "nl": ("Goed om te weten", "Hulp nodig?"),
    "en": ("Good to know", "Need help?"),
    "de": ("Gut zu wissen", "Brauchst du Hilfe?"),
}


def render_account_email(*, kind: str, locale: str, subject: str, body: str, action_url: str) -> str:
    """Keep the original token URL and show the validity notice from the text version."""
    lang = locale if locale in _COMMON else "nl"
    label, heading, intro, action = map(escape, _COPY[kind][lang])
    notice_heading, help_label = map(escape, _COMMON[lang])
    _, _, after = body.partition(f"\n{action_url}\n\n")
    notice = "<br>".join(escape(line) for line in after.strip().splitlines())
    title = escape(subject)
    href = escape(action_url, quote=True)

    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title>
<style>
@media only screen and (max-width: 520px) {{
  .canvas {{ padding: 20px 12px !important; }}
  .card-padding {{ padding-left: 18px !important; padding-right: 18px !important; }}
  .email-heading {{ font-size: 26px !important; }}
  .email-action {{ width: 100% !important; }}
  .email-action a {{ display: block !important; }}
}}
</style>
</head>
<body style="margin:0;background:#f3f6fb;color:#111827;font:16px Arial,sans-serif;">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" bgcolor="#f3f6fb">
<tr><td class="canvas" align="center" style="padding:40px 12px;">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:600px;background:#ffffff;border:1px solid #e7ebf2;border-radius:16px;">
<tr><td class="card-padding" bgcolor="#fcfdfe" style="padding:20px 28px;border-bottom:1px solid #e7ebf2;border-radius:16px 16px 0 0;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
    <tr>
      <td width="28"><img src="{_BRAND_ICON}" width="28" height="28" alt="" style="display:block;border:0;border-radius:6px;"></td>
      <td style="padding:0 10px;color:#111827;font:700 15px Arial,sans-serif;">FOMO Officer</td>
      <td align="right" style="color:#475569;font:13px/1.35 Arial,sans-serif;">{label}</td>
    </tr>
  </table>
</td></tr>
<tr><td class="card-padding" style="padding:28px;color:#111827;font:16px/1.55 Arial,sans-serif;">
  <h1 class="email-heading" style="margin:0 0 12px;font-size:30px;line-height:1.2;">{heading}</h1>
  <p style="margin:0 0 22px;color:#334155;">{intro}</p>
  <table class="email-action" role="presentation" cellspacing="0" cellpadding="0" style="margin:0 0 24px;">
    <tr><td align="center" bgcolor="#2359d9" style="border-radius:8px;mso-padding-alt:13px 20px;">
      <a href="{href}" style="display:inline-block;padding:13px 20px;color:#ffffff;background:#2359d9;border-radius:8px;text-decoration:none;font-weight:bold;mso-padding-alt:0;">{action} <span aria-hidden="true">&rarr;</span></a>
    </td></tr>
  </table>
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#edf2f9;border-radius:10px;">
    <tr><td style="padding:16px;color:#475569;font:14px/1.55 Arial,sans-serif;">
      <p style="margin:0 0 5px;color:#111827;font-weight:bold;">{notice_heading}</p>
      <p style="margin:0;">{notice}</p>
    </td></tr>
  </table>
</td></tr>
<tr><td class="card-padding" style="padding:17px 28px;border-top:1px solid #e7ebf2;color:#475569;font:13px/1.65 Arial,sans-serif;">
  {help_label} <a href="mailto:support@fomoofficer.com" style="color:#334155;">support@fomoofficer.com</a><br>
  <a href="https://fomoofficer.com" style="color:#475569;">fomoofficer.com</a>
</td></tr>
</table>
</td></tr>
</table>
</body></html>"""
