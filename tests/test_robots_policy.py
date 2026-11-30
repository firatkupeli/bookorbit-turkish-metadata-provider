import pytest

from app.robots import RobotsPolicy


@pytest.mark.parametrize(
    ("path", "allowed"),
    [
        ("/ara?q=kitap", False),
        ("/ara", True),
        ("/catalog-api/storefront-books?keyword=a", True),
        ("/admin/x", False),
        ("/admin/public", True),
        ("/foo/test.pdf", False),
        ("/foo/test.pdf?download=1", True),
        ("/caf%C3%A9", False),
    ],
)
def test_specific_rules_win_over_allow_root(path, allowed):
    policy = RobotsPolicy()
    policy.parse(
        """User-agent: *
Allow: /
Disallow: /ara?
Disallow: /admin/
Allow: /admin/public
Disallow: /*.pdf$
Disallow: /café""".splitlines()
    )
    assert policy.can_fetch("Kunye/0.7.0", "https://example.org" + path) is allowed


def test_allow_wins_tie_and_named_groups_combine():
    policy = RobotsPolicy()
    policy.parse(
        """User-agent: *
Disallow: /
User-agent: Kunye
Disallow: /x
User-agent: Kunye
Allow: /x
Disallow: /private""".splitlines()
    )
    assert policy.can_fetch("Kunye/0.7.0", "https://example.org/x")
    assert not policy.can_fetch("Kunye/0.7.0", "https://example.org/private")
    assert not policy.can_fetch("Other", "https://example.org/x")
