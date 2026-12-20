from datetime import datetime, timezone, timedelta

from app.database import (
    initialize_database,
    save_google_oauth_state,
    consume_google_oauth_state,
)


def test_google_oauth_state_can_be_saved_and_consumed():
    initialize_database()

    state = "test-oauth-state-123"
    verifier = "test-code-verifier-123"

    save_google_oauth_state(state, verifier)

    assert consume_google_oauth_state(state) == verifier


def test_google_oauth_state_cannot_be_reused():
    state = "test-oauth-state-456"
    verifier = "test-code-verifier-456"

    save_google_oauth_state(state, verifier)

    assert consume_google_oauth_state(state) == verifier
    assert consume_google_oauth_state(state) is None


def test_unknown_google_oauth_state_is_rejected():
    assert consume_google_oauth_state("unknown-state") is None
