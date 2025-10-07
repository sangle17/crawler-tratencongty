import random
import time
from typing import Optional

import requests
from tenacity import retry, stop_after_attempt, wait_exponential_jitter, retry_if_exception_type


class HttpClient:
	def __init__(self, user_agent: Optional[str] = None, min_delay: float = 1.0, max_delay: float = 2.5):
		self.session = requests.Session()
		self.user_agent = user_agent or (
			"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
			"(KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36"
		)
		self.min_delay = min_delay
		self.max_delay = max_delay

	def _polite_delay(self) -> None:
		if self.max_delay <= 0:
			return
		delay = random.uniform(self.min_delay, self.max_delay)
		time.sleep(delay)

	@retry(
		retry=retry_if_exception_type(requests.RequestException),
		wait=wait_exponential_jitter(initial=1, max=10),
		stop=stop_after_attempt(3),
	)
	def get(self, url: str, timeout: float = 20.0) -> requests.Response:
		headers = {"User-Agent": self.user_agent, "Accept": "text/html,application/xhtml+xml"}
		self._polite_delay()
		resp = self.session.get(url, headers=headers, timeout=timeout)
		resp.raise_for_status()
		return resp
