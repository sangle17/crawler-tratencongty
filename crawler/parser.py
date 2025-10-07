from typing import List, Dict, Tuple, Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup


def extract_links_from_search(html: str, base_url: str) -> List[str]:
	soup = BeautifulSoup(html, "lxml")
	links: List[str] = []
	containers = soup.select("div.search-result")
	if containers:
		for container in containers:
			for a in container.select("a[href]"):
				href = a.get("href", "").strip()
				if not href:
					continue
				links.append(urljoin(base_url, href))
	else:
		# Fallback for city/category pages: collect company detail links anywhere on the page
		for a in soup.select("a[href]"):
			href = (a.get("href") or "").strip()
			if not href:
				continue
			if "/company/" in href:
				links.append(urljoin(base_url, href))
	# Deduplicate while preserving order
	return list(dict.fromkeys(links))


def extract_next_page_url(html: str, base_url: str) -> Optional[str]:
	"""Best-effort pagination detection: find a link to the next page.
	Looks for rel=next or common next labels. Returns absolute URL or None.
	"""
	soup = BeautifulSoup(html, "lxml")
	# rel="next"
	a = soup.select_one("a[rel=next][href]")
	if a and a.get("href"):
		return urljoin(base_url, a.get("href"))
	# Common label-based fallbacks (Vietnamese/English)
	candidates = []
	for tag in soup.select("a[href]"):
		text = (tag.get_text() or "").strip().lower()
		if text in {"next", "tiếp", "tiếp theo", ">", "»"} or "sau" in text:
			candidates.append(tag)
	for tag in candidates:
		href = tag.get("href")
		if href:
			return urljoin(base_url, href)
	return None


def extract_details_from_jumbotron(html: str, base_url: str) -> Tuple[Dict[str, str], List[str]]:
	"""Return (fields, images).
	- Fields map column name -> value. Column name is the text before ':' in each line.
	- The company name is taken from <div class="jumbotron"> <h4> text.
	- If a value is an <img>, store its src; if relative, resolve against base_url.
	"""
	soup = BeautifulSoup(html, "lxml")
	jumbo = soup.select_one("div.jumbotron")
	if not jumbo:
		return {}, []

	fields: Dict[str, str] = {}
	image_links: List[str] = []

	# Company name from h4
	h4 = jumbo.find("h4")
	if h4:
		company_text = h4.get_text(strip=True)
		if company_text:
			fields["Company Name"] = company_text

	# Replace <br> with newlines to simplify splitting
	for br in jumbo.find_all("br"):
		br.replace_with("\n")

	text_lines: List[str] = []
	for line in jumbo.get_text("\n").splitlines():
		line = line.strip()
		if not line:
			continue
		text_lines.append(line)

	# Collect inline images and convert into pseudo-lines preserving position
	for img in jumbo.find_all("img"):
		src = (img.get("src") or "").strip()
		if not src:
			continue
		full = urljoin(base_url, src)
		image_links.append(full)

	# Parse key: value pairs from lines. If no ':', skip.
	for raw in text_lines:
		if ":" not in raw:
			continue
		key, value = raw.split(":", 1)
		key = key.strip()
		value = value.strip()
		fields[key] = value

	# For any fields where value was represented by an <img>, BeautifulSoup text won't carry src.
	# Heuristic: if key present in fields but value empty, try to find following <img> or any image.
	for label in list(fields.keys()):
		if fields[label]:
			continue
		img = jumbo.find("img")
		if img and img.get("src"):
			fields[label] = urljoin(base_url, img.get("src"))

	return fields, image_links
