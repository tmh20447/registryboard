"""Sign in with Authentik, or any other OpenID Connect provider. Set up entirely with environment variables.

Uses the authorization-code flow with PKCE, so a client secret is optional. Who the person is comes from the
provider's userinfo endpoint, fetched directly with the token we just received.
"""
import base64, hashlib, json, os, secrets, time
import urllib.error, urllib.parse, urllib.request

env = lambda k, d="": os.environ.get(k, d).strip()
ISSUER, CLIENT_ID, CLIENT_SECRET = env("OIDC_ISSUER"), env("OIDC_CLIENT_ID"), env("OIDC_CLIENT_SECRET")
ADMINS = [a.strip().casefold() for a in env("OIDC_ADMINS").replace("\n", ",").split(",") if a.strip()]
NAME = env("OIDC_NAME") or "Authentik"
on = lambda: bool(ISSUER and CLIENT_ID)
ONLY = on() and env("OIDC_ONLY").lower() in ("1", "true", "yes")
_doc = {}


class AuthError(RuntimeError):
    pass


def _call(url, data=None, headers=None):
    req = urllib.request.Request(url, urllib.parse.urlencode(data).encode() if data else None,
                                 {"User-Agent": "RegistryBoard", "Accept": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            why = json.load(e).get("error_description") or ""
        except Exception:
            why = ""
        raise AuthError(f"{NAME} answered with error {e.code}. {why}".strip())
    except (OSError, ValueError):
        raise AuthError(f"Couldn't reach {NAME} at {urllib.parse.urlparse(url).hostname}. Check the provider address in the container settings.")


def discover():
    if not _doc or time.time() - _doc["at"] > 3600:
        base = ISSUER.split("/.well-known/")[0].rstrip("/")
        d = _call(base + "/.well-known/openid-configuration")
        if str(d.get("issuer", "")).rstrip("/") != base:
            raise AuthError(f"The provider address should be {d.get('issuer')}. Correct OIDC_ISSUER in the container settings.")
        _doc.clear()
        _doc.update(d, at=time.time())
    return _doc


def start(session, callback):
    d = discover()
    verifier, state = secrets.token_urlsafe(48), secrets.token_urlsafe(24)
    session["flow"] = {"v": verifier, "s": state, "t": int(time.time())}
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    q = {"response_type": "code", "client_id": CLIENT_ID, "redirect_uri": callback, "scope": env("OIDC_SCOPES") or "openid profile email",
         "state": state, "code_challenge": challenge, "code_challenge_method": "S256"}
    url = d["authorization_endpoint"]
    return url + ("&" if "?" in url else "?") + urllib.parse.urlencode(q)


def finish(session, args, callback):
    flow = session.pop("flow", None)
    if not flow or not secrets.compare_digest(args.get("state", "").encode(), flow["s"].encode()) or time.time() - flow["t"] > 900:
        raise AuthError("That sign-in expired. Try again.")
    if args.get("error") or not args.get("code"):
        raise AuthError(args.get("error_description", "")[:200] or f"{NAME} didn't complete the sign-in.")
    d = discover()
    data = {"grant_type": "authorization_code", "code": args["code"], "redirect_uri": callback, "client_id": CLIENT_ID, "code_verifier": flow["v"]}
    if CLIENT_SECRET:
        data["client_secret"] = CLIENT_SECRET
    token = _call(d["token_endpoint"], data).get("access_token")
    if not token:
        raise AuthError(f"{NAME} didn't return a sign-in token.")
    who = _call(d["userinfo_endpoint"], headers={"Authorization": f"Bearer {token}"})
    name = str(who.get("preferred_username") or who.get("email") or who.get("sub") or "")
    match = next((k for k in ids(who) if k in ADMINS), None)
    if not match:
        raise AuthError(f"You're signed in as {name}, but that account can't manage this registry. Add it to OIDC_ADMINS in the container settings.")
    return {"name": name, "as": match}


def ids(who):
    """Everything about this person that an OIDC_ADMINS entry may match."""
    out = [who.get("preferred_username")]
    if who.get("email_verified") is True:  # an unverified address proves nothing
        out.append(who.get("email"))
    groups = who.get("groups")
    out += ["group:" + str(g) for g in (groups if isinstance(groups, list) else [])]
    return [str(x).casefold() for x in out if x]


def still_allowed(s):
    return bool(on() and s and s.get("as") in ADMINS)
