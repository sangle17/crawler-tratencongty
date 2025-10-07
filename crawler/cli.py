import argparse
import os
from typing import List, Dict

from dotenv import load_dotenv

from .http_client import HttpClient
from .llm_extractor import extract_digits_from_image_url
from .csv_transform import transform_csv_in_place
from .parser import extract_links_from_search, extract_details_from_jumbotron, extract_next_page_url
from .csv_writer import write_rows_csv


def get_env_float(name: str, default: float) -> float:
	try:
		return float(os.getenv(name, str(default)))
	except ValueError:
		return default


def main() -> None:
	load_dotenv()
	parser = argparse.ArgumentParser(description="Crawl links and details into CSV")
	parser.add_argument("--url", dest="base_url", default=os.getenv("BASE_URL", ""))
	parser.add_argument("--output", dest="output", default=os.getenv("OUTPUT_CSV", "output.csv"))
	parser.add_argument("--max-items", dest="max_items", type=int, default=int(os.getenv("MAX_ITEMS", "0")))
	# LLM image digits extraction
	parser.add_argument("--image-url", dest="image_url", default=os.getenv("IMAGE_URL", ""))
	parser.add_argument("--gemini-model", dest="gemini_model", default=os.getenv("GEMINI_MODEL", "gemini-1.5-flash"))
	# CSV transform using Gemini (default to hcm.csv or env HCM_CSV)
	parser.add_argument(
		"--transform-csv",
		dest="transform_csv",
		default=os.getenv("HCM_CSV", ""),
		help="Path to CSV to transform in place (replace image URLs with extracted digits)",
	)
	parser.add_argument(
		"--delay-min",
		dest="delay_min",
		type=float,
		default=get_env_float("REQUEST_DELAY_MIN_SECONDS", 1.0),
	)
	parser.add_argument(
		"--delay-max",
		dest="delay_max",
		type=float,
		default=get_env_float("REQUEST_DELAY_MAX_SECONDS", 2.5),
	)
	args = parser.parse_args()

	# If image_url provided, run LLM extraction flow and exit
	if args.image_url:
		try:
			result = extract_digits_from_image_url(args.image_url, model_name=args.gemini_model)
			print(result)
		except Exception as e:
			raise SystemExit(f"Image digits extraction failed: {e}")
		return

	# If transform_csv provided (via flag or env), run CSV transformation and exit
	csv_path = (args.transform_csv or "").strip()
	if not csv_path and os.path.isfile("hcm.csv"):
		csv_path = "hcm.csv"
	if csv_path:
		try:
			transform_csv_in_place(csv_path, backup=True, model_name=args.gemini_model)
			print(f"Transformed CSV in place: {csv_path}")
		except Exception as e:
			raise SystemExit(f"CSV transform failed: {e}")
		return

	if not args.base_url:
		raise SystemExit("BASE_URL or --url is required")

	client = HttpClient(min_delay=args.delay_min, max_delay=args.delay_max)

	# Step 1: paginate through listing pages and collect links
	all_links: List[str] = []
	page_url = args.base_url
	while True:
		search_resp = client.get(page_url)
		search_resp.encoding = search_resp.apparent_encoding or "utf-8"
		links = extract_links_from_search(search_resp.text, page_url)
		for link in links:
			if link not in all_links:
				all_links.append(link)
				if args.max_items and args.max_items > 0 and len(all_links) >= args.max_items:
					break
		if args.max_items and args.max_items > 0 and len(all_links) >= args.max_items:
			break
		next_url = extract_next_page_url(search_resp.text, page_url)
		if not next_url or next_url == page_url:
			break
		page_url = next_url

	if args.max_items and args.max_items > 0:
		all_links = all_links[: args.max_items]

	# Step 2: fetch details for each link
	rows: List[Dict[str, str]] = []
	for link in all_links:
		resp = client.get(link)
		resp.encoding = resp.apparent_encoding or "utf-8"
		fields, _images = extract_details_from_jumbotron(resp.text, link)
		if fields:
			fields.setdefault("Source URL", link)
			rows.append(fields)

	# Step 3: write to CSV
	write_rows_csv(args.output, rows)

	print(f"Wrote {len(rows)} rows to {args.output}")


if __name__ == "__main__":
	main()
