"""Convert only the primary message part into bounded, passive text."""
import re
import unicodedata
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser

from backend.services.support_mail import MAX_BYTES, MAX_BODY, MailUnavailable, _address


class _VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('style', 'script', 'head', 'svg', 'iframe', 'object', 'template'):
            self.skip += 1
        if not self.skip and tag in ('p', 'div', 'br', 'li', 'tr'):
            self.parts.append('\n')

    def handle_endtag(self, tag):
        if tag in ('style', 'script', 'head', 'svg', 'iframe', 'object', 'template') and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def _text_part(msg, depth=0):
    # No forwarded mail, report payloads, attachments or subresources.
    if depth > 5 or msg.get_filename() is not None or msg.get_content_disposition() == 'attachment':
        return ''
    kind = msg.get_content_type()
    if kind in ('multipart/mixed', 'multipart/report', 'multipart/related', 'multipart/alternative'):
        children = list(msg.iter_parts())
        if not children:
            return ''
        if kind == 'multipart/alternative':
            for preferred in ('text/plain', 'text/html'):
                for element in children:
                    if element.get_content_type() == preferred:
                        value = _text_part(element, depth + 1)
                        if value.strip():
                            return value
            return ''
        return _text_part(children[0], depth + 1)
    if kind not in ('text/plain', 'text/html') or msg.is_multipart():
        return ''
    value = msg.get_content(errors='replace')
    if kind == 'text/html':
        parser = _VisibleText()
        parser.feed(value)
        parser.close()
        value = ''.join(parser.parts)
    return value


# Apply to every sender and category; classification is not a security boundary.
_URL = re.compile(r'(?i)(?:[a-z][a-z0-9+.-]{1,20}://|www\.|(?:mailto|data|javascript):|(?:/|\b)(?:reset-password|verify-email)[?#])\S*')
_SECRET = re.compile(
    r'''(?ix)\b(?:access[_-]?token|reset[_-]?token|token|secret|otp|api[-_ ]?key|wachtwoord|password|passwort|
        code|pin|inlogcode|herstelcode|verificatiecode|bestätigungscode|verification\s+code|one-time\s+password)
        \b["']?[ \t]*(?:[:=][ \t]*|(?:is|ist)\b[ \t]*|(?=[\w\-]{4,}\b))\n?[ \t]*[^\n]+'''
)
_VALUE = re.compile(r'(?<!\w)(?:\d[ -]?){3,9}\d(?!\w)|[A-Za-z0-9_=-]{24,}')


def _plain(value, limit):
    value = unicodedata.normalize('NFKC', value).replace('\r\n', '\n').replace('\r', '\n').replace('\t', ' ')
    value = ''.join(c for c in value if c == '\n' or unicodedata.category(c) not in ('Cc', 'Cf', 'Cs'))
    value = _URL.sub('[…]', value)
    value = _SECRET.sub('[…]', value)
    value = _VALUE.sub('[…]', value)
    return re.sub(r'\n{3,}', '\n\n', value).strip()[:limit]


def readable(raw):
    if not raw or len(raw) > MAX_BYTES or b'\x00' in raw or raw.count(b'\n--') > 96:
        raise MailUnavailable()
    msg = BytesParser(policy=policy.default).parsebytes(raw)
    sender = _address(msg, 'From')
    title = str(msg['Subject'] or '') if len(msg.get_all('subject', [])) == 1 else ''
    return dict(sender=_plain(sender or '', 254), subject=_plain(title, 400), body=_plain(_text_part(msg), MAX_BODY))
