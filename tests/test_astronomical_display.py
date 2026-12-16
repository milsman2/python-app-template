"""Tests for astronomical data display functionality.

Uses sample file and real API call.
"""

import copy
import json
from pathlib import Path

import httpx

from sample_python_app.app.scheduler import start_scheduler
from sample_python_app.models import ForecastFeature, WeatherPointDataFeature
from sample_python_app.ui import display_astronomical_data


def test_display_with_sample_file(capsys, monkeypatch):
    """Test display of astronomical data from sample file."""

    def reject_request(*args, **kwargs):
        raise AssertionError("Sample display test must not make HTTP requests")

    monkeypatch.setattr(httpx.Client, "request", reject_request)
    sample_path = (
        Path(__file__).parent.parent
        / "data"
        / "weather"
        / "current_conditions_sample.json"
    )
    with open(sample_path, encoding="utf-8") as f:
        data = json.load(f)
    model = WeatherPointDataFeature.model_validate(data)
    astro = model.properties.astronomical_data
    assert astro.sunrise is not None
    forecast_path = sample_path.parent / "forecast_hourly_sample.json"
    with open(forecast_path, encoding="utf-8") as f:
        forecast = ForecastFeature.model_validate(json.load(f))
    display_astronomical_data(astro, forecast)
    out = capsys.readouterr().out
    # Check for synthwave dashboard box-drawing header
    assert "Synthwave" in out


def test_display_with_invalid_json():
    """Test WeatherPointDataFeature with invalid JSON structure."""
    bad_data = {"not": "a valid weather point"}
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        WeatherPointDataFeature.model_validate(bad_data)


def test_display_missing_astro():
    """Test WeatherPointDataFeature with missing astronomical_data."""
    with open("data/weather/current_conditions_sample.json", encoding="utf-8") as f:
        data = json.load(f)
    data2 = copy.deepcopy(data)
    del data2["properties"]["astronomicalData"]
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        WeatherPointDataFeature.model_validate(data2)


def test_display_with_real_api(capsys):
    """Test display of astronomical data from real API call."""
    url = "https://api.weather.gov/points/29.8469,-95.4689"
    response = httpx.get(
        url, headers={"User-Agent": "(myweatherapp.com, contact@myweatherapp.com)"}
    )
    assert response.status_code == 200
    data = response.json()
    model = WeatherPointDataFeature.model_validate(data)
    astro = model.properties.astronomical_data
    assert astro.sunrise is not None
    # Use scheduler in test mode to avoid infinite loop and NameError
    start_scheduler(test_mode=True)
    out = capsys.readouterr().out
    assert "Synthwave" in out
