import importlib


def test_defaults(monkeypatch):
    for var in ("T32_NODE", "T32_PORT", "T32_PROTOCOL", "T32_PACKLEN",
                "T32_TIMEOUT", "T32_ALLOW_WRITE", "T32_ALLOW_FLASH"):
        monkeypatch.delenv(var, raising=False)
    from trace32_mcp.config import Settings
    s = Settings.from_env()
    assert s.node == "localhost"
    assert s.port == 20000
    assert s.protocol == "TCP"
    assert s.allow_write is False
    assert s.allow_flash is False


def test_env_overrides(monkeypatch):
    monkeypatch.setenv("T32_NODE", "192.168.0.5")
    monkeypatch.setenv("T32_PORT", "20001")
    monkeypatch.setenv("T32_PROTOCOL", "udp")
    monkeypatch.setenv("T32_TIMEOUT", "5.5")
    monkeypatch.setenv("T32_ALLOW_WRITE", "yes")
    monkeypatch.setenv("T32_ALLOW_FLASH", "1")
    from trace32_mcp.config import Settings
    s = Settings.from_env()
    assert s.node == "192.168.0.5"
    assert s.port == 20001
    assert s.protocol == "UDP"
    assert s.timeout == 5.5
    assert s.allow_write is True
    assert s.allow_flash is True


def test_bad_values_fall_back(monkeypatch):
    monkeypatch.setenv("T32_PORT", "notanint")
    monkeypatch.setenv("T32_TIMEOUT", "")
    from trace32_mcp.config import Settings
    s = Settings.from_env()
    assert s.port == 20000
    assert s.timeout == 10.0
