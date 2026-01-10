# retry.py
import time
import random
from googleapiclient.errors import HttpError
from config import RETRY_MAX

def retry(fn):
    for i in range(RETRY_MAX):
        try:
            return fn()
        except HttpError as e:
            if e.resp.status in (403, 429, 500, 503):
                time.sleep((2 ** i) + random.random())
            else:
                raise
    raise RuntimeError("Maximum retry attempts exceeded.")
