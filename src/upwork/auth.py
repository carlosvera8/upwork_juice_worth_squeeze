"""
Upwork OAuth 1.0a authentication.

Upwork uses OAuth 1.0a (not 2.0). This module handles the full flow:
  1. Get a request token from Upwork
  2. Open browser for user authorization
  3. Exchange verifier for an access token
  4. Save/load access token to avoid re-auth on every run
"""
import json
import os
import webbrowser
from pathlib import Path

from requests_oauthlib import OAuth1Session

UPWORK_REQUEST_TOKEN_URL = "https://www.upwork.com/api/auth/v1/oauth/token/request"
UPWORK_AUTHORIZE_URL = "https://www.upwork.com/services/api/auth"
UPWORK_ACCESS_TOKEN_URL = "https://www.upwork.com/api/auth/v1/oauth/token/access"


def get_session(client_id: str, client_secret: str, token_path: str) -> OAuth1Session:
    """Return an authenticated OAuth1Session, loading saved token or running auth flow."""
    token_file = Path(token_path)

    if token_file.exists():
        token_data = json.loads(token_file.read_text())
        return OAuth1Session(
            client_id,
            client_secret=client_secret,
            resource_owner_key=token_data["oauth_token"],
            resource_owner_secret=token_data["oauth_token_secret"],
        )

    return _run_auth_flow(client_id, client_secret, token_file)


def _run_auth_flow(client_id: str, client_secret: str, token_file: Path) -> OAuth1Session:
    """Run the full OAuth 1.0a three-legged flow and save the access token."""
    # Step 1: request token
    oauth = OAuth1Session(client_id, client_secret=client_secret)
    fetch_response = oauth.fetch_request_token(UPWORK_REQUEST_TOKEN_URL)
    request_token = fetch_response.get("oauth_token")
    request_secret = fetch_response.get("oauth_token_secret")

    # Step 2: open browser for user authorization
    auth_url = f"{UPWORK_AUTHORIZE_URL}?oauth_token={request_token}"
    print(f"\nOpening browser for Upwork authorization:\n{auth_url}\n")
    webbrowser.open(auth_url)

    verifier = input("Paste the verifier code from Upwork here: ").strip()

    # Step 3: exchange verifier for access token
    oauth = OAuth1Session(
        client_id,
        client_secret=client_secret,
        resource_owner_key=request_token,
        resource_owner_secret=request_secret,
        verifier=verifier,
    )
    access_token_response = oauth.fetch_access_token(UPWORK_ACCESS_TOKEN_URL)

    token_data = {
        "oauth_token": access_token_response["oauth_token"],
        "oauth_token_secret": access_token_response["oauth_token_secret"],
    }
    token_file.write_text(json.dumps(token_data, indent=2))
    print(f"Access token saved to {token_file}")

    return OAuth1Session(
        client_id,
        client_secret=client_secret,
        resource_owner_key=token_data["oauth_token"],
        resource_owner_secret=token_data["oauth_token_secret"],
    )
