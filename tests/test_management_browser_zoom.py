"""Zoom oracle negative controls; no actual browser/process/network in pytest."""
import copy
import json

import pytest
from scripts.management_browser_zoom import prepare_profile, qualify_zoom, qualify_guard_negative


NORMAL = dict(innerWidth=1424, innerHeight=805, outerWidth=1440, outerHeight=900,
              devicePixelRatio=1, cssZoom="1", bodyZoom="1", visualScale=1)
ENLARGED = dict(innerWidth=712, innerHeight=402, outerWidth=1440, outerHeight=900,
                devicePixelRatio=2, cssZoom="1", bodyZoom="1", visualScale=1)


def test_real_zoom_preferences_use_default_partition_dictionary(tmp_path):
    profile = tmp_path / "owned"
    prepare_profile(profile, 2)
    value = json.loads((profile / "Default/Preferences").read_text())
    assert value["partition"]["default_zoom_level"]["x"] == pytest.approx(3.8017840169239308)


def test_profile_creation_never_overwrites_existing_preferences(tmp_path):
    profile = tmp_path / "existing"
    profile.mkdir()
    marker = profile / "Preferences"
    marker.write_bytes(b"existing operator data")
    with pytest.raises(FileExistsError):
        prepare_profile(profile, 2)
    assert marker.read_bytes() == b"existing operator data"


@pytest.mark.parametrize("factor", [0, -1, 3, "2", None, True, 2.0])
def test_unqualified_factors_are_rejected_before_profile_creation(tmp_path, factor):
    with pytest.raises(ValueError):
        prepare_profile(tmp_path / "absent", factor)
    assert not (tmp_path / "absent").exists()


def test_real_zoom_measurements_accept_unchanged_window_and_doubled_pixel_ratio():
    assert qualify_zoom(NORMAL, ENLARGED, ["Page.navigate", "Page.captureScreenshot"])


def test_ignored_scalar_preference_cannot_be_promoted_to_200_percent():
    with pytest.raises(ValueError, match="pixel ratio"):
        qualify_zoom(NORMAL, NORMAL, [])


@pytest.mark.parametrize("field,value", [
    ("cssZoom", "2"), ("bodyZoom", "2"), ("visualScale", 2),
    ("outerWidth", 720), ("innerWidth", 1424), ("innerHeight", 805),
    ("devicePixelRatio", 1), ("innerWidth", float("nan")), ("innerWidth", True),
])
def test_proxy_or_invalid_measurements_fail_closed(field, value):
    wrong = copy.deepcopy(ENLARGED)
    wrong[field] = value
    with pytest.raises(ValueError):
        qualify_zoom(NORMAL, wrong, [])


@pytest.mark.parametrize("method", [
    "Emulation.setDeviceMetricsOverride", "Emulation.setPageScaleFactor",
    "Emulation.setDeviceScaleFactor",
])
def test_emulation_is_not_browser_zoom_even_if_dimensions_look_correct(method):
    with pytest.raises(ValueError, match="emulation"):
        qualify_zoom(NORMAL, ENLARGED, [method])


def test_negative_guard_requires_observed_interception_and_exact_failure():
    assert qualify_guard_negative({"blocked_delta": 1, "errorText": "net::ERR_BLOCKED_BY_CLIENT"})


@pytest.mark.parametrize("observed", [
    {"blocked_delta": 0, "errorText": None},  # CSP blocked first, not a CDP test.
    {"blocked_delta": 0, "errorText": "net::ERR_BLOCKED_BY_CLIENT"},
    {"blocked_delta": 1, "errorText": "net::ERR_CONNECTION_REFUSED"},
    {"blocked_delta": 2, "errorText": "net::ERR_BLOCKED_BY_CLIENT"},
    {"blocked_delta": True, "errorText": "net::ERR_BLOCKED_BY_CLIENT"},
])
def test_csp_failure_or_unrelated_network_error_cannot_pass_the_guard_control(observed):
    with pytest.raises(ValueError, match="negative control"):
        qualify_guard_negative(observed)
