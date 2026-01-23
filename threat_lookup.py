import os
import sys
import json
import requests

API_KEY = os.getenv("VT_API_KEY")

if not API_KEY:
    print("Error: VT_API_KEY not set")
    sys.exit(1)

def lookup_hash(file_hash):
    url = f"https://www.virustotal.com/api/v3/files/{file_hash}"
    headers = {
        "x-apikey": API_KEY
    }

    response = requests.get(url, headers=headers)

    if response.status_code != 200:
        print("Error fetching data from VirusTotal")
        print(f"Status Code: {response.status_code}")
        return None

    return response.json()

def main():
    if len(sys.argv) != 2:
        print("Usage: python threat_lookup.py <hash OR hashes.txt>")
        sys.exit(1)

    input_value = sys.argv[1]

    # Determine single vs batch mode
    if input_value.endswith(".txt"):
        with open(input_value, "r") as f:
            hashes = [line.strip() for line in f if line.strip()]
    else:
        hashes = [input_value]

    for file_hash in hashes:
        print(f"\nAnalyzing hash: {file_hash}")

        data = lookup_hash(file_hash)
        if not data:
            continue

        # ✅ STATUS EXTRACTION (this is the key line)
        stats = data["data"]["attributes"]["last_analysis_stats"]

        # Console output
        print("=== Threat Analysis Summary ===")
        print(f"Malicious: {stats['malicious']}")
        print(f"Suspicious: {stats['suspicious']}")
        print(f"Undetected: {stats['undetected']}")
        print(f"Harmless: {stats['harmless']}")

        # Build JSON result
        result = {
            "hash": file_hash,
            "malicious": stats["malicious"],
            "suspicious": stats["suspicious"],
            "undetected": stats["undetected"],
            "harmless": stats["harmless"],
            "mitre_techniques": ["T1059", "T1105"] if stats["malicious"] > 0 else []
        }

        # Append result to file
        with open("results.json", "a") as outfile:
            json.dump(result, outfile)
            outfile.write("\n")

if __name__ == "__main__":
    main()

