import requests

# Test simple
response = requests.get("http://localhost:8000/")
print("API Status:", response.json())

# Test complet
data = {
    "name": "Ahmed Test",
    "language": "fr",
    "r1": 4, "r2": 3, "r3": 5, "r4": 2, "r5": 4,
    "i1": 5, "i2": 4, "i3": 3, "i4": 5, "i5": 4,
    "a1": 2, "a2": 3, "a3": 2, "a4": 1, "a5": 2,
    "s1": 4, "s2": 5, "s3": 4, "s4": 3, "s5": 4,
    "e1": 3, "e2": 4, "e3": 3, "e4": 4, "e5": 3,
    "c1": 5, "c2": 4, "c3": 5, "c4": 4, "c5": 5
}

response = requests.post("http://localhost:8000/", json=data)
result = response.json()
print("RIASEC Scores:", result["riasec_scores"])
print("Dominant Profile:", result["dominant_profile"])