"""Lookup configuration; private material is read from mounted files only."""
import os
from pathlib import Path

from .lookup import FarmerLookup, LookupConfig
from .profile import FarmerReferenceError

SETTING_PREFIX = "REGISTRY_FARMER_REFERENCE_"


def setting(name, default=None):
    """One Farmer-reference setting, from REGISTRY_FARMER_REFERENCE_<name>."""
    value = os.environ.get(SETTING_PREFIX + name)
    return default if value is None else value


def _pem(name):
    """A PEM given inline (<name>) or as a mounted file (<name>_FILE)."""
    inline = (setting(name) or "").strip()
    if inline:
        return inline
    return Path(required(name + "_FILE")).read_text()


def required(name):
    value = (setting(name) or "").strip()
    if not value:
        raise FarmerReferenceError("FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED", "REGISTRY_FARMER_REFERENCE_" + name + " is not set")
    return value


def configured_lookup():
    try:
        config = LookupConfig(url=required("DCI_URL"), sender_id=required("SENDER_ID"),
            source_id=required("SOURCE_ID"), signing_key=Path(required("SIGNING_KEY_FILE")).read_text(),
            signing_kid=required("SIGNING_KID"), source_public_key=_pem("SOURCE_PUBLIC_KEY"),
            source_kid=required("SOURCE_KID"), consent_audience=required("CONSENT_AUDIENCE"),
            consent_controller=required("CONSENT_CONTROLLER"), consent_purpose=required("CONSENT_PURPOSE"),
            consent_scopes=tuple(value.strip() for value in required("CONSENT_SCOPES").split(",") if value.strip()),
            algorithm=setting("SIGNING_ALGORITHM", "RS256"),
            source_algorithm=setting("SOURCE_ALGORITHM", "RS256"))
        return FarmerLookup(config)
    except FarmerReferenceError:
        raise
    except (OSError, ValueError, TypeError) as error:
        raise FarmerReferenceError("FARMER_REFERENCE_LOOKUP_CONFIGURATION_REQUIRED",
                                   "the lookup settings and key files: " + type(error).__name__) from None
