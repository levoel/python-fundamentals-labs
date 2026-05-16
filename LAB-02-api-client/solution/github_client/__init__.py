"""GitHub Issues API client — эталон."""
from solution.github_client.client import GitHubClient
from solution.github_client.models import Issue, Label, User
from solution.github_client.settings import Settings

__all__ = ["GitHubClient", "Issue", "Label", "User", "Settings"]
