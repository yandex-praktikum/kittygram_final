import json
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def request(base_url, path, *, status=200, data=None, content_type=None):
    try:
        response = urlopen(Request(f'{base_url}{path}', data=data), timeout=5)
    except HTTPError as error:
        response = error
    with response:
        if response.status != status:
            raise RuntimeError(f'{path}: expected {status}, got {response.status}')
        if content_type and content_type not in response.headers['Content-Type']:
            raise RuntimeError(f'{path}: unexpected Content-Type')
        return response.read()


def wait_for_gateway(base_url):
    deadline = time.monotonic() + 60
    while True:
        try:
            return request(base_url, '/', content_type='text/html')
        except (URLError, TimeoutError, RuntimeError):
            if time.monotonic() >= deadline:
                raise
            time.sleep(2)


def main(base_url):
    page = wait_for_gateway(base_url)
    bundle = re.search(rb'src="(/static/js/[^"]+)"', page)
    if b'<title>Kittygram</title>' not in page or bundle is None:
        raise RuntimeError('The gateway did not return the Kittygram build')
    request(base_url, bundle[1].decode(), content_type='javascript')
    for route in ('/signin', '/kittygram', '/kittygram/signin'):
        if b'<title>Kittygram</title>' not in request(base_url, route):
            raise RuntimeError(f'{route}: expected the Kittygram page')
    request(base_url, '/django-static/admin/css/base.css', content_type='text/css')
    request(base_url, '/admin/login/', content_type='text/html')
    request(base_url, '/static/js/missing.js', status=404)
    request(base_url, '/media/missing.jpg', status=404)
    request(base_url, '/api/cats/', status=401, content_type='application/json')
    errors = request(
        base_url, '/api/users/', status=400,
        data=b'username=newuser&password=', content_type='application/json',
    )
    if 'password' not in json.loads(errors):
        raise RuntimeError('Djoser did not validate the empty password')
    print('Kittygram HTML, JS, routes, admin, media and API checks passed')


if __name__ == '__main__':
    main(sys.argv[1].rstrip('/'))
