from app.api.auth import ProfileUpdateRequest, RegisterRequest


def test_register_request_accepts_full_name():
    payload = RegisterRequest(
        email="alice@example.com",
        password="securepass123",
        full_name="Alice Johnson",
    )

    assert payload.full_name == "Alice Johnson"
    assert payload.email == "alice@example.com"


def test_profile_update_request_accepts_full_name():
    payload = ProfileUpdateRequest(full_name="Alice Johnson Updated")

    assert payload.full_name == "Alice Johnson Updated"
