from prompt_change_auditor.redaction import has_pii, has_secret, redact_text


def test_redact_secret_and_pii():
    text = "token" + "=not_a_real_secret_value email person@mail.invalid phone +1 415 555 1212"
    redacted = redact_text(text)
    assert "not_a_real_secret_value" not in redacted
    assert "person@mail.invalid" not in redacted
    assert "<REDACTED_SECRET>" in redacted
    assert "<REDACTED_PII>" in redacted
    assert has_secret(text)
    assert has_pii(text)
