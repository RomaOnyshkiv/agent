import os
from unittest.mock import patch

import pytest

from agent.config.config_reader import ConfigReader


class TestConfigReader:

    def test_get_returns_env_var_when_set(self):
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-test-123"}):
            result = ConfigReader.get("anthropic_api_key")

        assert result == "sk-test-123", "Should return env var value"

    def test_get_raises_when_key_missing(self):
        with patch.dict(os.environ, {}, clear=False):
            with pytest.raises(RuntimeError, match="Config key not found"):
                ConfigReader.get("definitely_missing_key_xyz_999")

    def test_get_or_default_returns_default_when_missing(self):
        result = ConfigReader.get_or_default("definitely_missing_key_xyz_999", "fallback")

        assert result == "fallback", "Should return default when key not found"

    def test_env_var_takes_priority_over_yaml(self):
        with patch.dict(os.environ, {"MODEL": "claude-opus-override"}):
            result = ConfigReader.get("model")

        assert result == "claude-opus-override", "Env var should take priority over yaml"
