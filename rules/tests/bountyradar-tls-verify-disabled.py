import httpx
import requests

# ruleid: bountyradar-tls-verify-disabled
httpx.AsyncClient(timeout=10.0, follow_redirects=True, verify=False)
# ruleid: bountyradar-tls-verify-disabled
requests.get("https://example.com", verify=False)
# ok: bountyradar-tls-verify-disabled
httpx.AsyncClient(timeout=10.0, follow_redirects=True)
# ok: bountyradar-tls-verify-disabled
requests.get("https://example.com")
