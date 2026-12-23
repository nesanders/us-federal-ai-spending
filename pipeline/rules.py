"""Matching rules, reviewed by hand against every description they touch."""
import re

VENDORS = ["OpenAI", "Anthropic", "Microsoft Copilot", "Google Gemini / Vertex AI", "Perplexity", "xAI Grok",
           "Amazon Bedrock / Q", "Meta Llama"]
_NAMED = [("OpenAI", r"open ?ai\b|chat ?gpt|advanced model units"),
          ("Anthropic", r"anthropic|\bclaude (ai|for|ent|code)|^claude\b(?! d| p)"),
          ("Google Gemini / Vertex AI", r"google gemini|gemini (for gov|ent)|vertex ai|gemini enterprise licenses"),
          ("Microsoft Copilot", r"(microsoft|m?365|ms).{0,45}copilot|copilot (stud|power|lic)|copilot 365|professional services for copilot"),
          ("Perplexity", r"perplexity"), ("xAI Grok", r"\bgrok\b"), ("Amazon Bedrock / Q", r"(amazon|aws) bedrock|\bamazon q\b")]
_DIRECT = [("OpenAI", "^OPENAI"), ("Anthropic", "^ANTHROPIC"), ("Perplexity", "^PERPLEXITY"), ("xAI Grok", r"^X\.?AI( |,|$)")]
_REJECT = [(r"pepper", "Claude Pepper Federal Building"),
           (r"openairframe", "Unrelated aircraft research"),
           (r"benchtop shakers", 'Lab shaker: "open air" cut off as "open ai"'),
           (r"surface", 'Surface "Copilot+" PC hardware'),
           (r"varonis|zendesk|secures microsoft|network copilot|clara copilot|camber|\bct copilot|ai copilot challenge|code generation assurance",
            "Third-party product that works with, or is branded, copilot"),
           (r"countersoft|480 user license", "Countersoft Gemini project tracker, not Google"),
           (r"explainable|\bxai\b", "Explainable AI (XAI), not the company"),
           (r"collective|copilots|tube assy|copilotbleed|window|windshield|copilot seat|lighting|helico|^copilot training|UH-1Y", "Aircraft part, repair or pilot training"),
           (r"license bundle", 'Avionics test software or unclear "copilot license bundle"')]
_LOOSE = r"copilot|\bopen ?ai|chat ?gpt|anthropic|claude|google.*gemini|gemini.*(licen|subs)|\bgrok\b|\bxai\b"


def classify(desc, recipient):
    """Return ('keep', [vendors]) or ('reject', reason) or ('ignore', None)."""
    d, r = desc or "", recipient or ""
    direct = [v for v, p in _DIRECT if re.search(p, r, re.I)]
    if not direct:
        for p, why in _REJECT:
            if re.search(p, d, re.I) and re.search(_LOOSE, d, re.I):
                return "reject", why
    vs = [v for v, p in _NAMED if re.search(p, d, re.I)]
    vs += [v for v in direct if v not in vs]
    if vs:
        return "keep", vs
    if re.search(_LOOSE, d, re.I):
        return "reject", "Different product, person or place"
    return "ignore", None


def scope(vendors, d):
    d = d or ""
    if len(vendors) > 1:
        return "Shared across vendors"
    if re.search(r"professional services|readiness review|training", d, re.I):
        return "Services or training"
    if re.search(r"azure", d, re.I) and vendors[0] == "OpenAI":
        return "Via Microsoft Azure"
    if re.search(r"google core services|teams premium|g5 and copilot|copilot power platform", d, re.I):
        return "Bundled with other software"
    return "Dedicated"


# Phrases that mention a product without saying it is used.
_STRIP = (r"(like|similar to( a)?|much like|e\.g\.,?) (chat ?gpt|gpt-?4)|chat ?gpt-?like|openai-compatible|openai open-sourced|"
          r"hydrology copilot|the copilot systems|management copilot|analyzer copilot|\(rsl\) copilot|concerns copilot|ct copilot|"
          r"and copilots that|window or copilot|copilot for appian|or copilot for internal")
USE = {"OpenAI": r"open ?ai\b|chat ?g[pt]{2}|\bgpt-?\s?[345]|\bo3-mini", "Anthropic": r"anthropic|\bclaude\b",
       "Google Gemini / Vertex AI": r"gemini|vertex ?ai|google vertex|notebooklm|agentspace|google chrome generative",
       "Microsoft Copilot": r"co-?pilot", "Perplexity": r"perplexity", "xAI Grok": r"\bxai\b|\bgrok\b",
       "Amazon Bedrock / Q": r"bedrock|amazon q\b|aws q\b|codewhisperer", "Meta Llama": r"\bllama\b|\bmeta,|meta pilot"}
COTS = {**USE, "Google Gemini / Vertex AI": r"gemini|vertex|notebooklm|\bveo\b", "Meta Llama": r"\bllama\b"}


def use_matches(text):
    t = re.sub(_STRIP, " ", re.sub(r"\s+", " ", text), flags=re.I)
    out = {}
    for v, p in USE.items():
        m = re.search(p, t, re.I)
        if m:
            out[v] = t[max(0, m.start() - 80):m.end() + 80].strip()
    return out
