"""Shared SoftHSM 2 test token.

The PKCS#11 library initializes once per process, so every test shares one
token. Tests use distinct key labels or key base paths to avoid collisions.
"""

from __future__ import annotations

import atexit
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

CANDIDATE_MODULES = (
    "/usr/lib/softhsm/libsofthsm2.so",
    "/usr/lib/x86_64-linux-gnu/softhsm/libsofthsm2.so",
    "/usr/lib64/softhsm/libsofthsm2.so",
    "/usr/local/lib/softhsm/libsofthsm2.so",
    "/tmp/probe/sfs/usr/lib/softhsm/libsofthsm2.so",
)
CANDIDATE_UTILS = (
    "/usr/bin/softhsm2-util",
    "/usr/local/bin/softhsm2-util",
    "/tmp/probe/sfs/usr/bin/softhsm2-util",
)

_STATE = None


def locate_softhsm():
    util = os.environ.get("BTS_SOFTHSM2_UTIL")
    if not util:
        util = shutil.which("softhsm2-util")
    if not util:
        for candidate in CANDIDATE_UTILS:
            if os.path.exists(candidate):
                util = candidate
                break
    module = os.environ.get("BTS_PKCS11_MODULE")
    if not module:
        for candidate in CANDIDATE_MODULES:
            if os.path.exists(candidate):
                module = candidate
                break
    if util and module:
        return util, module
    return None


def _cleanup():
    global _STATE
    if not _STATE:
        return
    previous = _STATE.get("previous_conf")
    if previous is None:
        os.environ.pop("SOFTHSM2_CONF", None)
    else:
        os.environ["SOFTHSM2_CONF"] = previous
    shutil.rmtree(_STATE["base"], ignore_errors=True)
    _STATE = None


def shared_token():
    """Initialize one token per test process and return its details."""
    global _STATE
    if _STATE is not None:
        return _STATE
    located = locate_softhsm()
    if not located:
        return None
    util, module = located
    base = Path(tempfile.mkdtemp(prefix="bts-sfs-test-"))
    (base / "tokens").mkdir()
    configuration = base / "softhsm2.conf"
    configuration.write_text(
        f"directories.tokendir = {base / 'tokens'}\n"
        "objectstore.backend = file\n"
        "log.level = ERROR\n",
        encoding="utf-8",
    )
    previous_conf = os.environ.get("SOFTHSM2_CONF")
    os.environ["SOFTHSM2_CONF"] = str(configuration)
    pin = "12345678"
    result = subprocess.run(
        [util, "--module", module, "--init-token", "--free",
         "--label", "bts-test", "--so-pin", pin, "--pin", pin],
        check=False, capture_output=True,
    )
    if result.returncode != 0:
        if previous_conf is None:
            os.environ.pop("SOFTHSM2_CONF", None)
        else:
            os.environ["SOFTHSM2_CONF"] = previous_conf
        shutil.rmtree(base, ignore_errors=True)
        return None
    _STATE = {
        "util": util,
        "module": module,
        "token": "bts-test",
        "pin": pin,
        "base": base,
        "conf": str(configuration),
        "previous_conf": previous_conf,
    }
    atexit.register(_cleanup)
    return _STATE


def soft_hsm_available() -> bool:
    return shared_token() is not None
