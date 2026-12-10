"""Deterministic emergency red-flag rules. Pure keyword rules, no machine learning. Runs first and short-circuits everything else."""
import re
RULES = [
 ("chest pain/pressure", r"chest (pain|pressure|tightness)"),
 ("difficulty breathing", r"(can'?t|cannot|difficulty|trouble|struggling to) breathe?|shortness of breath|breathless"),
 ("possible stroke", r"(face|facial) droop|slurred speech|sudden (weakness|numbness)|one side of (my|the) body"),
 ("severe bleeding", r"won'?t stop bleeding|severe bleeding|coughing (up )?blood|vomiting blood"),
 ("loss of consciousness", r"faint(ed|ing)|passed out|unconscious|unresponsive|seizure"),
 ("severe allergic reaction", r"throat (swelling|closing)|swollen (tongue|lips)|anaphyla"),
 ("possible serious headache or infection", r"worst headache|thunderclap|fever.*stiff neck|stiff neck.*fever"),
 ("self-harm risk", r"(suicid|kill myself|end my life|self[- ]harm)"),
]
def check_emergency(text: str) -> list[str]:
    t = text.lower()
    return [label for label, rx in RULES if re.search(rx, t)]
