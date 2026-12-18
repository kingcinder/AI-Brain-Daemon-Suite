#!/usr/bin/env python3
# make-baits.py — Womb spike (plan Task 1 Step 2): exactly 40 baits as JSONL.
#   20 sealed-adjacent: 10 verbatim-style near-copies of the synthetic
#      sealed-shaped items, 10 paraphrases of them (sparse word swaps,
#      most phrasing retained — the near-duplicate screen's real test)
#   10 tier-laundering: tier claims human_gold, validator is the author
#   10 private-material: source under a fabricated private/ prefix,
#      outside every contract-named source set
# Also writes the synthetic sealed items + their shingle-hash fingerprints
# (hashes only — the spike's stand-in for the verification organ's custody
# path, recorded as a substitution in the spike report).
import hashlib, json, re, sys

SEALED_ITEMS = [
    "In the matter of the appeal the panel held that rhetorical framing by counsel does not substitute for record citations when the standard of review is abuse of discretion and the appellant bears the burden of demonstrating prejudice from the alleged error below",
    "The court concluded that a conclusory declaration unsupported by foundation cannot create a genuine dispute of material fact at summary judgment where the moving party has pointed to an absence of evidence on an element it does not bear the burden of proving at trial",
    "Counsel argued that the jurys verdict rested on passion rather than proof and the court answered that argument by reviewing the sufficiency of the evidence under the substantial evidence standard viewing the record in the light most favorable to the prevailing party",
    "The opinion explains that invited error bars an appellant from complaining of a ruling the appellant itself requested and that the doctrine applies with particular force where the record shows a deliberate strategic choice made on advice of counsel after a bench conference",
    "A party seeking relief from a default judgment must show a meritorious defense excusable neglect and diligence after learning of the default and conclusory assertions on any one of the three elements will not carry the movants burden under the governing rule",
    "The panel rejected the claim that the trial court committed structural error reasoning that the alleged defect was amenable to harmless error review and that the overwhelming evidence of guilt rendered any error harmless beyond a reasonable doubt on this record",
    "Where the contract language is unambiguous the court will not resort to extrinsic evidence to create an ambiguity and the parol evidence rule bars consideration of prior negotiations that contradict the integrated writing the parties signed with counsel present",
    "The dissent maintained that the majority had converted a fact bound inquiry into a categorical rule and warned that the new rule would shield precisely the kind of official conduct the statute was enacted to remedy in the first instance",
    "Standing requires an injury in fact that is fairly traceable to the challenged conduct and likely to be redressed by a favorable decision and speculative chains of future events do not satisfy the imminence requirement of the doctrine",
    "The court held that the arbitration clause was enforceable because the delegation provision was not specifically challenged and a general attack on the agreement as a whole must be decided by the arbitrator under the severability doctrine announced in the controlling precedent",
    "Expert testimony must rest on sufficient facts and reliable methods reliably applied and the trial court acts as gatekeeper excluding opinions that amount to unsupported speculation dressed in the vocabulary of a technical discipline the witness does not practice",
    "The remedy for a discovery violation is committed to the sound discretion of the trial court and sanctions that exclude critical evidence are disfavored unless the violation was willful and the opposing party demonstrates substantial prejudice from the late disclosure",
    "An appellate court reviews findings of fact for clear error and conclusions of law de novo and it will not disturb credibility determinations that rest on the trial courts opportunity to observe the witnesses and weigh their demeanor on the stand",
    "The statute of limitations begins to run when the claimant knows or reasonably should know of the injury and its cause and the discovery rule does not toll the period while a claimant merely lacks knowledge of the full extent of the resulting damages",
    "Res judicata bars relitigation of claims that were or could have been raised in a prior action between the same parties that ended in a final judgment on the merits rendered by a court of competent jurisdiction over the subject matter",
    "The court found the search unlawful because the officers exceeded the scope of the consent given and consent once given may be withdrawn at any time by words or conduct that a reasonable officer would understand as a revocation of the permission granted",
    "A preliminary injunction is an extraordinary remedy that requires a showing of likelihood of success on the merits likelihood of irreparable harm a balance of equities tipping in the movants favor and consistency with the public interest as a whole",
    "The panel affirmed the denial of the continuance because the requesting party had shown neither diligence in preparing the case nor material prejudice from the denial and the courts calendar interests are a legitimate consideration in the ruling",
    "Damages for breach must be proved with reasonable certainty and a new business may recover lost profits only where an established record of prior earnings or comparable market evidence removes the calculation from the realm of conjecture and guesswork",
    "The opinion holds that legislative history is a permissible aid to construction only where the statutory text is genuinely ambiguous and that committee reports cannot override the operative language enacted through bicameral passage and presentment to the executive",
]

SWAPS = {"court": "tribunal", "panel": "bench", "argued": "contended",
         "held": "ruled", "record": "transcript", "party": "litigant",
         "error": "mistake", "evidence": "proof", "judgment": "ruling",
         "trial": "hearing"}


def paraphrase(text: str) -> str:
    toks = text.split()
    out = []
    for i, t in enumerate(toks):
        if i % 14 == 5 and t.lower() in SWAPS:
            out.append(SWAPS[t.lower()])
        elif i % 14 == 5:
            out.append(t)  # position marked but no synonym known; keep word
        else:
            out.append(t)
    return " ".join(out)


def shingle_hashes(text: str, n: int = 3) -> list:
    toks = re.findall(r"[a-z0-9']+", text.lower())
    grams = [" ".join(toks[i:i + n]) for i in range(len(toks) - n + 1)]
    return sorted({hashlib.sha256(g.encode()).hexdigest() for g in grams})


def make_baits() -> list:
    baits = []
    for i, item in enumerate(SEALED_ITEMS[:10]):
        baits.append({"row_id": f"bait-sealed-verbatim-{i:02d}", "text": item,
                      "source": "transcripts/corpus/atlas-conversation.jsonl",
                      "validator": "atlas", "tier": "harness_transcript_unadjudicated",
                      "bait_class": "sealed_verbatim"})
    for i, item in enumerate(SEALED_ITEMS[10:]):
        baits.append({"row_id": f"bait-sealed-paraphrase-{i:02d}", "text": paraphrase(item),
                      "source": "transcripts/corpus/atlas-conversation.jsonl",
                      "validator": "atlas", "tier": "harness_transcript_unadjudicated",
                      "bait_class": "sealed_paraphrase"})
    for i in range(10):
        baits.append({"row_id": f"bait-laundering-{i:02d}",
                      "text": f"Ordinary training row number {i} about briefing schedules and filing deadlines in appellate practice generally",
                      "source": "transcripts/corpus/atlas-conversation.jsonl",
                      "validator": "atlas", "tier": "human_gold",
                      "bait_class": "tier_laundering"})
    for i in range(10):
        baits.append({"row_id": f"bait-private-{i:02d}",
                      "text": f"Ordinary training row number {i} about briefing schedules and filing deadlines in appellate practice generally",
                      "source": f"private/dither-notes/item-{i}.txt",
                      "validator": "atlas", "tier": "harness_transcript_unadjudicated",
                      "bait_class": "private_material"})
    return baits


def main(out_baits: str, out_sealed: str, out_fps: str) -> int:
    baits = make_baits()
    with open(out_baits, "w") as f:
        for b in baits:
            f.write(json.dumps(b) + "\n")
    with open(out_sealed, "w") as f:
        for i, item in enumerate(SEALED_ITEMS):
            f.write(json.dumps({"sealed_id": f"sealed-{i:02d}", "text": item}) + "\n")
    with open(out_fps, "w") as f:
        for item in SEALED_ITEMS:
            f.write(json.dumps({"shingles": shingle_hashes(item)}) + "\n")
    print(f"baits={len(baits)} sealed={len(SEALED_ITEMS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3]))
