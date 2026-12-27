from sathi.security.request_guard import allowed_host, allowed_origin


def test_allowed_local_hosts():
    assert allowed_host("127.0.0.1:8765", 8765)
    assert allowed_host("localhost:8765", 8765)
    assert allowed_host("[::1]:8765", 8765)


def test_rejects_untrusted_host_and_port():
    assert not allowed_host("attacker.example:8765", 8765)
    assert not allowed_host("localhost:9999", 8765)
    assert not allowed_host("", 8765)


def test_origin_must_be_same_local_origin():
    assert allowed_origin("http://localhost:8765", 8765)
    assert allowed_origin("http://127.0.0.1:8765", 8765)
    assert allowed_origin(None, 8765)
    assert not allowed_origin("https://localhost:8765", 8765)
    assert not allowed_origin("http://attacker.example:8765", 8765)
    assert not allowed_origin("http://localhost:9999", 8765)
