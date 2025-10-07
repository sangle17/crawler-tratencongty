from typing import List, Dict
import csv
import os


def write_rows_csv(file_path: str, rows: List[Dict[str, str]]) -> None:
	if rows is None:
		rows = []
	# Ensure directory exists
	dirname = os.path.dirname(file_path)
	if dirname:
		os.makedirs(dirname, exist_ok=True)
	# Determine header
	header_keys = []
	seen = set()
	for row in rows:
		for k in row.keys():
			if k not in seen:
				seen.add(k)
				header_keys.append(k)
	with open(file_path, "w", encoding="utf-8", newline="") as f:
		if header_keys:
			writer = csv.DictWriter(f, fieldnames=header_keys, extrasaction="ignore")
			writer.writeheader()
			for row in rows:
				writer.writerow({k: row.get(k, "") for k in header_keys})
		else:
			# No data: write empty file
			f.write("")
