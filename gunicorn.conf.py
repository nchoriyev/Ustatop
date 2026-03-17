import multiprocessing

bind = '127.0.0.1:8000'
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = 'gthread'
threads = 2
timeout = 120
keepalive = 5

accesslog = '/var/log/ustatop/gunicorn-access.log'
errorlog = '/var/log/ustatop/gunicorn-error.log'
loglevel = 'info'

max_requests = 1000
max_requests_jitter = 50
