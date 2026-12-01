from urllib.parse import urljoin, urlparse


def build_public_url(endpoint, **values):
    from flask import current_app, url_for

    path = url_for(endpoint, **values)
    base_url = current_app.config.get('PUBLIC_BASE_URL')
    if not base_url:
        return url_for(endpoint, _external=True, **values)

    parsed = urlparse(base_url)
    if (
        parsed.scheme not in {'http', 'https'}
        or not parsed.netloc
        or parsed.query
        or parsed.fragment
        or parsed.username
        or parsed.password
    ):
        raise ValueError('PUBLIC_BASE_URL must be an HTTP(S) origin or base path.')
    return urljoin(base_url.rstrip('/') + '/', path.lstrip('/'))


def is_safe_url(target, host_url):
    if not target:
        return False
    ref = urlparse(urljoin(host_url, target))
    base = urlparse(host_url)
    return ref.scheme in {'http', 'https'} and ref.netloc == base.netloc
