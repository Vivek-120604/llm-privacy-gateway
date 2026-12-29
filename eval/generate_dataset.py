"""Record labels at insertion time without importing the detector."""

import json
import random
from pathlib import Path


def generate():
    r = random.Random(712)
    pick = r.choice
    rows = []
    # Each # is a digit. Each ~ in a field uses the same random separator.
    packs = {
        "IN-DPDP": (
            300,
            [
                "bhai plz chek",
                "मेरा डेटा",
                "kyc krdo",
                "pls confirm",
                "yeh thik h?",
                "otp nhi aaya",
                "refund chahiye",
                "verify ASAP",
            ],
            [
                "SKU ABCD1234Z",
                "version 1234-5678-900",
                "order 543212346789",
                "batch 0000-0000-0000",
                "price ₹99.90",
                "ref ABCDE123Z",
            ],
            {
                "AADHAAR": ("adharr|aadhar|id", "3###~####~####|8###~####~####"),
                "PAN": ("pan|pann", "ABCPD~####~K|xyzpt~####~b"),
                "UPI": ("upi|pay", "pay.###@okbank|p## @ ybl|demo##@upi"),
                "PHONE": ("call|mob", "+91~9####~#####|+91 8####~#####"),
                "BANK": ("account|अकाउंट|acct|a/c|bank|खाता", "####~#####~#####"),
                "IFSC": ("ifsc|branch", "SBIN~0######|abcd~0######"),
                "EMAIL": ("mail", "demo+####@example.test|hi### @ example.org"),
            },
        ),
        "EU-GDPR": (
            75,
            [
                "bitte prüfen",
                "pls confirme",
                "facture rejetée",
                "verifica esto",
                "invoice typo",
                "adresse?",
            ],
            [
                "build 1.2.3.4",
                "host 300.1.2.3",
                "DE12345678",
                "release v3.1.4",
                "example@localhost",
            ],
            {
                "IBAN": ("iban", "DE##~####~####~####~####~##|NL##~DEMO~####~####~##"),
                "VAT": ("tax|vat", "DE###~###~###|IT###########|FRAB#########"),
                "EMAIL": ("mail", "demo+####@example.test|hi### @ example.org"),
                "IP": ("host|ip", "192.0.2.1##|203.0.113.2#"),
                "PHONE": (
                    "tel|ruf",
                    "+33 6 ##~##~##~##|+49 151 ###~####|+34 6 ##~##~##~##",
                ),
            },
        ),
        "US-HIPAA": (
            75,
            [
                "patient msg",
                "plz chekc",
                "chart update",
                "callback?",
                "clinic intake",
                "verify details",
            ],
            [
                "invoice 123-45-123",
                "release 2024-06-01",
                "case MRN-23",
                "ext 555-0100",
                "room 1999",
            ],
            {
                "SSN": ("ssn|social", "9##~##~####"),
                "MRN": ("record|file", "mrn: #######|MRN-#######|MRN A#######"),
                "PHONE": ("phone|call", "(202) 555-01##|+1 202 555 01##|202.555.01##"),
                "EMAIL": ("email", "demo+####@example.test|hi### @ example.org"),
                "DOB": ("dob|born", "199#-04-1#|11/1#/198#|04.1#.200#"),
            },
        ),
    }
    for policy, (n, intros, negatives, rules) in packs.items():
        for i in range(n):
            text = pick(intros) + pick(["... ", " → ", " : ", " 🙏 "])
            labels = []
            if i % 5 == 4:
                text += negatives[i // 5 % len(negatives)] + f" (ticket {i})"
            else:
                for k in range(1 + (i % 3 != 0)):
                    kind = list(rules)[(i - i // 5 + k * 2) % len(rules)]
                    prefix, formats = rules[kind]
                    if k:
                        text += pick(["; also ", " / ", " aur ", ", "])
                    text += pick(prefix.split("|")) + " "
                    fmt = pick(formats.split("|")).replace(
                        "~", pick(["", " ", "-", "–", "‑"])
                    )
                    value = "".join(pick("0123456789") if c == "#" else c for c in fmt)
                    labels.append([len(text), len(text) + len(value), kind])
                    text += value
                text += pick(["!", " ??", " pls", "...", " 👍", ""])
            rows.append(dict(policy=policy, text=text, labels=labels))
    r.shuffle(rows)
    return rows


if __name__ == "__main__":
    rows = generate()
    Path(__file__).with_name("dataset.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    )
    print(len(rows), "messages")
