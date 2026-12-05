#!/usr/bin/env python3
"""Build scoped, verbatim side texts for the v4 pairs -> annot/texts_v2/{pair}_{side}.txt
Sources are archived in raw_v2/ (html + html2txt output). Lines are selected by exact content markers so the
selection is reproducible and auditable; nothing is paraphrased.
PH side of PH-CN is a composite: only passages that news outlets explicitly attribute to the DFA statement of
2026-11-04 (plus Lazaro's own X post), because dfa.gov.ph blocks fetching (tier: official_via_wire, reconstructed)."""
import pathlib
R = pathlib.Path("raw_v2"); OUT = pathlib.Path("annot/texts_v2"); OUT.mkdir(parents=True, exist_ok=True)


def lines(f):
    # collapse any unicode whitespace run (NBSP, thin spaces in fmprc pages) to one ASCII space
    return [" ".join(l.split()) for l in (R / f).read_text().split("\n")]


def between(f, start, stop, skip=()):
    """lines from the first line starting with `start` up to (excluding) the first later line starting with `stop`"""
    L = lines(f)
    i = next(k for k, l in enumerate(L) if l.startswith(start))
    j = next(k for k in range(i + 1, len(L)) if L[k].startswith(stop))
    return [l for l in L[i:j] if not any(l.startswith(s) for s in skip)]


def pick(f, starts):
    """exact lines beginning with each marker, in the given order"""
    L = lines(f)
    return [next(l for l in L if l.startswith(s)) for s in starts]


TEXTS = {
    "US-CN-2026-11-11_US": pick("US-CN-2026-11-11_US.txt", ["At China’s request, Secretary of State"]),
    "US-CN-2026-11-11_CN": pick("US-CN-2026-11-11_CN.txt", ["On November 11, 2026, Member of the Political Bureau",
                                                           "Wang Yi said that President Xi Jinping’s visit"]),
    "CA-CN-FM-2026-11-17_CA": between("CA-CN-FM-2026-11-17_CA.txt", "November 17, 2026 - Shenzhen", "Related products"),
    "CA-CN-FM-2026-11-17_CN": pick("CA-CN-FM-2026-11-17_CN.txt", [
        "On November 17, 2026, Member of the Political Bureau", "Wang Yi said that thanks to the strategic guidance",
        "Anita Anand said that the momentum"]),
    "GR-TR-2026-11-28_TR": between("GR-TR-2026-11-28_TR.txt", "Cumhurbaşkanı Recep Tayyip Erdoğan, Yunanistan",
                                   "Cumhurbaşkanlığı İletişim Başkanlığını aşağıdaki"),
    "GR-TR-2026-11-28_GR": pick("GR-TR-2026-11-28_GR_enikos.txt", [
        "Σύμφωνα με την ελληνική Προεδρία, κατά τη διάρκεια", "Ο Πρόεδρος της Δημοκρατίας Κωνσταντίνος Αν. Τασούλας αναφέρθηκε",
        "Ο κ. Τασούλας υπογράμμισε, επίσης", "Ο Πρόεδρος της Δημοκρατίας πρόσθεσε"]),
    "PH-CN-2026-11-03_CN": between("PH-CN-2026-11-03_CN.txt", "On November 3, 2026, Member of the Political Bureau", "Links:"),
    "PH-CN-2026-11-03_PH": (
        pick("PH-CN-2026-11-03_PH_dzrh.txt", [
            "In a statement from the Department of Foreign Affairs (DFA), it confirmed",
            "“I had a telephone call with Chinese Foreign Minister Wang Yi",
            "“Both sides emphasized the need for continued diplomatic dialogue",
            "The conversation also reflected the interest of both sides",
            "“The two ministers shared the understanding that such a relationship rests on three principles",
            "According to Secretary Lazaro, good relations",
            "Secretary Lazaro also stressed that the Philippines takes its responsibilities as ASEAN Chair",
            "For his part, Foreign Minister Wang conveyed",
            "Both ministers assured each other",
            "Secretary Lazaro and Minister Wang also covered “other matters of concern”",
            "“The Philippines remains committed to a stable, predictable"])),
    "IN-CN-2026-09-12_IN": between("IN-CN-2026-09-12_IN.txt", "Prime Minister Shri Narendra Modi met with H.E.", "PM @narendramodi"),
    "IN-CN-2026-09-12_CN": between("IN-CN-2026-09-12_CN.txt", "On the afternoon of September 12 local time", "Cai Qi and Wang Yi"),
    "AM-AZ-2026-11-12_AM": between("AM-AZ-2026-11-12_AM.txt", "Prime Minister of the Republic of Armenia Nikol Pashinyan met", "← Back to list"),
    "AM-AZ-2026-11-12_AZ": between("AM-AZ-2026-11-12_AZ.txt", "President of the Republic of Azerbaijan Ilham Aliyev met", "Higher resolution"),
}
for k, v in TEXTS.items():
    (OUT / f"{k}.txt").write_text("\n\n".join(v) + "\n")
    print(f"{k}: {len(v)} paragraphs, {sum(len(x.split()) for x in v)} words")
