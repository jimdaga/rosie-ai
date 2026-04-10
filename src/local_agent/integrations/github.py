"""GitHub connection testing."""
import requests


def test_github_connection(token: str) -> dict:
    """Test GitHub connection with Personal Access Token.

    Args:
        token: GitHub Personal Access Token (classic or fine-grained)

    Returns:
        dict with keys: username, name

    Raises:
        Exception: If connection fails (401 Invalid token, 403 Rate limit, network error)
    """
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }
    try:
        response = requests.get("https://api.github.com/user", headers=headers, timeout=10)
    except requests.ConnectionError:
        raise Exception("Cannot reach api.github.com — check your network connection")
    except requests.Timeout:
        raise Exception("Connection to GitHub timed out — try again later")

    if response.status_code == 200:
        data = response.json()
        return {
            "username": data["login"],
            "name": data.get("name", ""),
        }
    elif response.status_code == 401:
        raise Exception("Invalid token — verify your GitHub Personal Access Token has not expired")
    elif response.status_code == 403:
        raise Exception("Rate limit exceeded or insufficient permissions — try again later")
    else:
        raise Exception(f"GitHub API error: {response.status_code}")
