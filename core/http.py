import ssl
import urllib.request

import certifi

# PyInstaller-frozen builds don't reliably pick up the OS's CA trust store
# for stdlib urllib (unlike curl/browsers, which use the OS keychain
# directly) — this caused CERTIFICATE_VERIFY_FAILED on macOS. Pin the SSL
# context to certifi's bundled CA file instead of relying on defaults.
_SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())


def urlopen(request: urllib.request.Request, timeout: float):
    return urllib.request.urlopen(request, timeout=timeout, context=_SSL_CONTEXT)
