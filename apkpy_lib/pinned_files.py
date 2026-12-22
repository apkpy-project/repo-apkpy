"""Files that are fetched once and kept in ``~/.apkpy``.

Google's typefaces (google_fonts.py) and the Material Symbols
(material_symbols.py) are too many to ship, so the one an app asks for is
fetched the first time it is needed and read from the disk after that. So is
the org.json jar ``apkpy translate`` runs Java with (lib_translate/jvm.py).

* The address is always one public file of one fixed commit, or one jar of
  one fixed version on Maven Central. A redirect to anywhere else is refused.
* Nothing about the app, the computer or the person goes with the request.
* No more than ``limit`` bytes are read, and ``accept`` has to say yes to them
  before they are kept. It is asked again every time the kept copy is read, so
  a file that was changed or cut short is fetched again and never used.

``APKPY_OFFLINE=1`` never fetches anything.
"""
import hashlib
import os
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

HOST = "raw.githubusercontent.com"
MAVEN = "repo1.maven.org"
TIMEOUT = 20
#: After the network failed once, how long the next file waits to try again.
#: An app with twenty icons would otherwise wait for twenty timeouts.
REST = 60

_COMMIT = re.compile(r"[0-9a-f]{40}\Z")
_PART = re.compile(r"[A-Za-z0-9,\[\]_-][A-Za-z0-9,\[\]._-]*\Z")
_MAVEN_PART = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]*\Z")
_failed_at = [None]


class Unavailable(Exception):
    """The file is not on this computer and could not be fetched.

    ``lasting`` is True when asking again will not help: the server answered
    that the file is not there, or sent another one.
    """

    def __init__(self, message, lasting=False):
        Exception.__init__(self, message)
        self.lasting = lasting


def home():
    """Where everything ApkPy keeps for this person lives."""
    return os.path.join(os.path.expanduser("~"), ".apkpy")


def offline():
    return os.environ.get("APKPY_OFFLINE", "").strip() not in ("", "0")


def git_sha1(data):
    """The name Git gives a file with these bytes."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _check_address(repo, commit, path):
    parts = repo.split("/") + path.split("/")
    if not _COMMIT.match(commit) or len(repo.split("/")) != 2 or not all(
            _PART.match(part) for part in parts):
        raise ValueError("not a pinned file: %r" % ((repo, commit, path),))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _download(repo, commit, path, limit):
    """The bytes of one file of one commit. Tests put their own in its place."""
    url = "https://%s/%s/%s/%s" % (HOST, repo, commit, urllib.parse.quote(path))
    request = urllib.request.Request(url, headers={"User-Agent": "apkpy"})
    with urllib.request.build_opener(_NoRedirect).open(request, timeout=TIMEOUT) as answer:
        return answer.read(limit + 1)


def maven_url(group, artifact, version):
    """The address of one jar of one version on Maven Central."""
    if not all(_MAVEN_PART.match(part) for part in group.split(".") + [artifact, version]):
        raise ValueError("not a pinned jar: %r" % ((group, artifact, version),))
    return "https://%s/maven2/%s/%s/%s/%s-%s.jar" % (
        MAVEN, group.replace(".", "/"), artifact, version, artifact, version)


def _download_url(url, limit):
    """The bytes at one fixed address. Tests put their own in its place."""
    request = urllib.request.Request(url, headers={"User-Agent": "apkpy"})
    with urllib.request.build_opener(_NoRedirect).open(request, timeout=TIMEOUT) as answer:
        return answer.read(limit + 1)


def _read(target, limit):
    try:
        with open(target, "rb") as handle:
            return handle.read(limit + 1)
    except OSError:
        return None


def _keep(target, data):
    """Written beside the target and moved over it, so nobody reads half."""
    folder = os.path.dirname(target)
    os.makedirs(folder, exist_ok=True)
    handle, partial = tempfile.mkstemp(prefix=".part-", dir=folder)
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(data)
        os.replace(partial, target)
    except BaseException:
        try:
            os.remove(partial)
        except OSError:
            pass
        raise


def fetch(repo, commit, path, target, limit, accept, announce=None):
    """The bytes of ``path``, from ``target`` or from the pinned commit.

    ``accept(data)`` is True for the file that was expected. ``announce()``
    is called right before a download starts.
    """
    _check_address(repo, commit, path)
    return _fetch(HOST, lambda: _download(repo, commit, path, limit),
                  target, limit, accept, announce)


def fetch_maven(group, artifact, version, target, limit, accept, announce=None):
    """The bytes of one jar of Maven Central, from ``target`` or from there.
    The same rules as :func:`fetch`."""
    url = maven_url(group, artifact, version)
    return _fetch(MAVEN, lambda: _download_url(url, limit), target, limit, accept, announce)


def _fetch(host, download, target, limit, accept, announce):
    kept = _read(target, limit)
    if kept is not None and len(kept) <= limit and accept(kept):
        return kept
    if offline():
        raise Unavailable("APKPY_OFFLINE is set")
    if _failed_at[0] is not None and time.monotonic() - _failed_at[0] < REST:
        raise Unavailable("there was no connection a moment ago")
    if announce is not None:
        announce()
    try:
        data = download()
    except urllib.error.HTTPError as error:
        # An answer, so the connection is fine: only this file is not there.
        raise Unavailable("%s answered %s" % (host, error.code), lasting=True)
    except (OSError, ValueError) as error:
        _failed_at[0] = time.monotonic()
        reason = getattr(error, "reason", None) or error
        raise Unavailable("no connection to %s (%s)" % (host, reason))
    except Exception as error:
        raise Unavailable("the download stopped (%s)" % error.__class__.__name__)
    _failed_at[0] = None
    if len(data) > limit or not accept(data):
        raise Unavailable("the file that arrived is not the one expected, so it was not kept",
                          lasting=True)
    try:
        _keep(target, data)
    except OSError as error:
        raise Unavailable("it could not be saved in %s (%s)" % (
            os.path.dirname(target), error.strerror or error.__class__.__name__))
    return data
