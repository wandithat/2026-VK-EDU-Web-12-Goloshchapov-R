"""Standalone WSGI application used for Homework 6 benchmarks (no Django)."""
from urllib.parse import parse_qs
from pathlib import Path

STATIC_FILE = Path('/app/static/sample.html')


def application(environ, start_response):
    method = environ.get('REQUEST_METHOD', 'GET')
    query = parse_qs(environ.get('QUERY_STRING', ''))
    post = {}

    if method == 'POST':
        try:
            length = int(environ.get('CONTENT_LENGTH') or 0)
        except ValueError:
            length = 0
        raw = environ['wsgi.input'].read(length).decode('utf-8', errors='replace')
        post = parse_qs(raw)

    path = environ.get('PATH_INFO', '/')

    if path == '/static-sample':
        body = STATIC_FILE.read_bytes()
        headers = [
            ('Content-Type', 'text/html; charset=utf-8'),
            ('Content-Length', str(len(body)))
        ]
    else:
        lines = [f'Method: {method}', f'Path: {path}', 'GET parameters:']
        lines.extend(f'{k}={v}' for k, values in query.items() for v in values)
        lines.append('POST parameters:')
        lines.extend(f'{k}={v}' for k, values in post.items() for v in values)
        body = ('\n'.join(lines) + '\n' + ('Benchmark response.\n' * 40)).encode()
        headers = [
            ('Content-Type', 'text/plain; charset=utf-8'),
            ('Content-Length', str(len(body)))
        ]
        if path.startswith('/bench/cache'):
            headers.append(('X-Cacheable', '1'))

    start_response('200 OK', headers)
    return [body]