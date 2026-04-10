"""Jira Cloud connection testing."""
import requests


def test_jira_connection(email: str, api_token: str, server_url: str) -> str:
    """Test Jira Cloud connection with email + API token.

    Uses Basic Auth with email:api_token against /rest/api/3/myself endpoint.

    Args:
        email: Atlassian account email
        api_token: API token from https://id.atlassian.com/manage-profile/security/api-tokens
        server_url: Jira Cloud server URL (e.g., "https://mycompany.atlassian.net")

    Returns:
        Display name of authenticated user

    Raises:
        Exception: If connection fails (401 Unauthorized, network error, etc.)
    """
    url = f"{server_url.rstrip('/')}/rest/api/3/myself"
    try:
        response = requests.get(
            url,
            auth=(email, api_token),
            headers={"Accept": "application/json"},
            timeout=10
        )
    except requests.ConnectionError:
        raise Exception(f"Cannot reach {server_url} — check the URL and your network connection")
    except requests.Timeout:
        raise Exception(f"Connection to {server_url} timed out — try again later")

    if response.status_code == 200:
        data = response.json()
        return data.get("displayName", data.get("accountId", "Unknown user"))
    elif response.status_code == 401:
        raise Exception("401 Unauthorized — verify your email and API token")
    elif response.status_code == 403:
        raise Exception("403 Forbidden — your API token may lack required permissions")
    else:
        raise Exception(f"Jira API error: {response.status_code} {response.reason}")
