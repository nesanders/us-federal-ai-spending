"""Articles and pages cited on the site, and the records each one relates to.

Every entry was opened and read on RETRIEVED. Government pages are saved in
data/raw/web/. News articles are copyrighted, so only their details are kept.
"""
RETRIEVED = "2026-12-23"
FS, NG, GSA = "https://fedscoop.com/", "https://www.nextgov.com/", "https://www.gsa.gov/about-gsa/newsroom/news-releases/"
# key: (publisher, title, date published, url, saved copy)
SOURCES = {
    "gsa-openai-2025": ("GSA", "GSA Announces New Partnership with OpenAI, Delivering Deep Discount to ChatGPT Gov-Wide Through MAS", "2025-08-06", GSA + "gsa-announces-new-partnership-with-openai-delivering-deep-discount-to-chatgpt-08062025", "gsa_oa25"),
    "gsa-anthropic-2025": ("GSA", "GSA Strikes Another OneGov Deal with Anthropic to Offer Claude AI to all Branches of Gov for Just $1", "2025-08-12", GSA + "gsa-strikes-onegov-deal-with-anthropic-08122025", "gsa_an25"),
    "gsa-google-2025": ("GSA", "GSA, Google Announce Transformative ‘Gemini for Government’ OneGov Agreement", "2025-08-21", GSA + "gsa-google-announce-gemini-onegov-agreement-08212025", "gsa_goog"),
    "gsa-microsoft-2025": ("GSA", "Multi-Billion Dollar GSA OneGov Agreement with Microsoft Brings Steep Discounts", "2025-09-02", GSA + "multibillion-dollar-gsa-onegov-agreement-with-microsoft-brings-steep-discounts-09022025", "gsa_ms"),
    "gsa-xai-2025": ("GSA", "GSA and xAI Partner on $0.42 per Agency Agreement to Accelerate Federal AI Adoption", "2025-09-25", GSA + "gsa-xai-partner-to-accelerate-federal-ai-adoption-09252025", "gsa_xai"),
    "gsa-perplexity-2025": ("GSA", "GSA and Perplexity Sign First Direct to Government Deal to Accelerate AI Adoption", "2025-11-19", GSA + "gsa-perplexity-sign-first-direct-to-gov-deal-11192025", "gsa_pplx"),
    "gsa-openai-2026": ("GSA", "GSA Expands OneGov AI Offerings with Discounted, Consumption-Based Access to OpenAI’s ChatGPT", "2026-09-10", GSA + "gsa-expands-onegov-ai-offerings-with-discounted-openais-chatgpt-09102026", "gsa_openai"),
    "gsa-buy": ("GSA", "List of current AI offers", "2026-12-15", "https://www.gsa.gov/super-intelligence/buy-si", "gsa_buyai"),
    "hhs-chatgpt": ("FedScoop", "HHS rolls out ChatGPT across the department", "2025-09-09", FS + "hhs-rolls-out-chatgpt-across-department/", ""),
    "opm-rollout": ("FedScoop", "OPM makes Copilot and ChatGPT available to its workforce", "2025-09-19", FS + "opm-makes-copilot-chatgpt-available-workforce-onegov/", ""),
    "hhs-claude": ("FedScoop", "HHS rolls out Claude departmentwide", "2025-12-03", FS + "hhs-rolls-out-claude-anthropic-ai-tool/", ""),
    "onegov-review": ("FedScoop", "GSA’s OneGov strategy won quick raves from federal IT leaders. Will it have staying power?", "2026-02-25", FS + "gsa-onegov-tech-buying-agency-it-leaders-review/", ""),
    "ban": ("Nextgov/FCW", "Trump directs government to ‘immediately cease’ using Anthropic technology", "2026-02-27", NG + "defense/2026/02/trump-directs-government-immediately-cease-using-anthropic-technology/411778/", ""),
    "ban-fallout": ("FedScoop", "Anthropic faces fallout across federal agencies from DOD clash", "2026-02-28", FS + "anthropic-claude-dod-federal-agency-fallout-trump-hegseth/", ""),
    "ban-shed": ("Nextgov/FCW", "Agencies begin to shed Anthropic contracts following Trump’s directive", "2026-03-02", NG + "acquisition/2026/03/agencies-begin-shed-anthropic-contracts-following-trumps-directive/411823/", ""),
    "ban-uses": ("FedScoop", "NASA chatbots, Treasury coding, OPM drafting: How agencies have deployed Claude", "2026-03-04", FS + "nasa-chatbots-treasury-coding-opm-drafting-agencies-deployed-claude/", ""),
    "ban-secret-service": ("FedScoop", "Secret Service ditches Anthropic’s Claude", "2026-03-09", FS + "secret-service-anthropic-fallout-ai-model/", ""),
    "ban-state": ("Nextgov/FCW", "State offloads Claude as underpinning model in flagship StateChat", "2026-03-10", NG + "acquisition/2026/03/state-offloads-claude-underpinning-model-flagship-statechat/412022/", ""),
    "injunction": ("FedScoop", "District court temporarily blocks Anthropic ban, supply-chain risk designation", "2026-03-27", FS + "district-court-temporarily-blocks-anthropic-ban-supply-chain-risk-designation/", ""),
    "hhs-models": ("Nextgov/FCW", "OpenAI's advanced models have gone live for government use", "2026-08-04", NG + "artificial-intelligence/2026/08/openais-advanced-models-have-gone-live-government-use/415213/", ""),
    "openai-pricing": ("Nextgov/FCW", "GSA unveils new, token-based OneGov discount with OpenAI", "2026-09-10", NG + "acquisition/2026/09/gsa-unveils-new-token-based-onegov-discount-openai/415908/", ""),
    "claude-extension": ("Nextgov/FCW", "Anthropic extends $1 per user OneGov deal by a month", "2026-09-17", NG + "acquisition/2026/09/anthropic-extends-1-user-onegov-deal-month/416047/", ""),
    "hhs-bridge": ("FedScoop", "HHS to make sole-source award to Anthropic ahead of broader AI competition", "2026-10-20", FS + "hhs-sole-source-award-anthropic-ai-claude/", ""),
    "hhs-bridge-2": ("FedScoop", "HHS sole-source award to Anthropic continues to raise questions", "2026-10-23", FS + "hhs-sole-source-award-to-anthropic-continues-to-raise-questions/", ""),
    "claude-pricing": ("Nextgov/FCW", "GSA unveils token-based OneGov pricing for Claude", "2026-10-27", NG + "acquisition/2026/10/gsa-unveils-token-based-onegov-pricing-claude/416855/", ""),
    "perplexity-moderate": ("FedScoop", "FedRAMP 20x picks up steam with first full ‘Class C’ certification to AI company", "2026-11-03", FS + "fedramp-20x-first-full-class-c-certification-ai-company/", ""),
    "gemini-extension": ("Nextgov/FCW", "Google extends Gemini OneGov deal for three months", "2026-11-18", NG + "acquisition/2026/11/google-extends-gemini-onegov-deal-three-months/417304/", ""),
    "cftc": ("FedScoop", "CFTC announces intent to buy Anthropic services without open competition", "2026-12-09", FS + "cftc-sole-source-anthropic-claude-carahsoft/", ""),
    "ban-ruling": ("FedScoop", "Trump administration attempts to punish, ban Anthropic were unlawful, judge rules", "2026-08-28", FS + "anthropic-government-ban-court-ruling/", ""),
    "ban-responses": ("FedScoop", "Anthropic faces different government responses as Pentagon battle continues", "2026-09-04", FS + "anthropic-government-responses-pentagon-battle-continues-claude/", ""),
    "dod-ruling": ("Nextgov/FCW", "Anthropic loses legal fight to shed DOD's designation as a 'supply-chain risk'", "2026-09-28", NG + "acquisition/2026/09/anthropic-lawsuit-supply-chain-risk/416255/", ""),
    "dod-ruling-law": ("Holland & Knight", "D.C. Circuit Upholds Exclusion of Anthropic from DOW Supply Chain Under FASCSA", "", "https://www.hklaw.com/en/insights/publications/2026/09/dc-circuit-upholds-exclusion-of-anthropic-from-dow-supply-chain", ""),
    "pentagon-200m": ("Nextgov/FCW", "Pentagon awards multiple companies $200M contracts for AI tools", "2025-07-14", NG + "acquisition/2025/07/pentagon-awards-multiple-companies-200m-contracts-ai-tools/406698/", ""),
    "copilot-gov-price": ("Secureframe", "Microsoft 365 Copilot GCC Add-on Pricing", "", "https://secureframe.com/marketplace/microsoft/m365-copilot-gcc-sub-add-on", ""),
    "copilot-price": ("Microsoft", "Microsoft Copilot Plans and Pricing - Enterprise", "", "https://www.microsoft.com/en-us/copilot/pricing/enterprise", ""),
    "carahsoft-raid": ("Nextgov/FCW", "FBI’s Carahsoft raid comes amid allegations of price-fixing", "2024-09-25", NG + "acquisition/2024/09/fbis-carahsoft-raid-comes-amid-allegations-price-fixing/399820/", ""),
    "carahsoft-raid-2": ("FedScoop", "Headquarters of government IT contractor Carahsoft raided by FBI", "2024-09-24", FS + "carahsoft-gov-it-contractor-raided-by-fbi/", ""),
    "reseller-review": ("Nextgov/FCW", "GSA expands contract reviews to resellers", "2025-06-04", NG + "acquisition/2025/06/gsa-expands-contract-reviews-resellers/405773/", ""),
    "reseller-flip": ("FedScoop", "GSA plans to ‘flip’ the role of tech resellers with OneGov strategy", "2025-06-18", FS + "gsa-plans-to-flip-the-role-of-tech-resellers-with-onegov-strategy/", ""),
    "reseller-markups": ("Nextgov/FCW", "GSA wants answers from resellers about markups and equipment maker relationships", "2026-01-22", NG + "acquisition/2026/01/gsa-wants-answers-resellers-about-markups-and-equipment-maker-relationships/410859/", ""),
    "gsa-markups": ("GSA", "GSA Seeks Industry Ideas to Enhance Reseller Market Oversight and Value", "2026-01-22", GSA + "gsa-seeks-industry-ideas-to-enhance-reseller-market-oversight-and-value-01222026", "gsa_res"),
    "protest": ("Nextgov/FCW", "Protest hits GSA’s $1-a-year agreements with OpenAI and Anthropic", "2025-08-22", NG + "acquisition/2025/08/protest-hits-gsas-1-year-agreements-openai-and-anthropic/407615/", ""),
    "aws-models": ("Amazon", "Amazon Bedrock models get FedRAMP High and DoD IL-4/5 approval in AWS GovCloud (US)", "2025-05-23", "https://aws.amazon.com/about-aws/whats-new/2025/05/amazon-bedrock-models-fedramp-high-dod-il-4-5-govcloud/", ""),
    "chatgpt-guide": ("Carahsoft", "OpenAI Government Solution Offer purchase guide (PDF)", "", "https://static.carahsoft.com/concrete/files/4817/7619/8131/Purchase_Guide_One_Pager_OpenAI_-_FINAL.pdf", ""),
    "fr-openai": ("FedRAMP", "Marketplace listing: ChatGPT Enterprise and API Platform", "2026-12-23", "https://www.fedramp.gov/marketplace/products/FR2533155773/", "fr_openai"),
    "fr-perplexity": ("FedRAMP", "Marketplace listing: Perplexity Enterprise and API Platform", "2026-12-23", "https://www.fedramp.gov/marketplace/products/FR2604643715/", "fr_pplx"),
    "fr-xai": ("FedRAMP", "Marketplace listing: Grok for Government", "2026-12-23", "https://www.fedramp.gov/marketplace/products/FR2618542150/", "fr_xai"),
    "fr-claude": ("FedRAMP", "Marketplace listing: Claude", "2026-12-23", "https://www.fedramp.gov/marketplace/products/FR2633053633/", "fr_claude"),
}
OA, AN, CP, GO, PX = "OpenAI", "Anthropic", "Microsoft Copilot", "Google Gemini / Vertex AI", "Perplexity"
DOD, DOE = "Department of Defense", "Department of Energy"
HHS, OPM, TRE, STA = "Department of Health and Human Services", "Office of Personnel Management", "Department of the Treasury", "Department of State"
DHS, NASA, DOC, CFTC, FCC, DOT = "Department of Homeland Security", "National Aeronautics and Space Administration", "Department of Commerce", "Commodity Futures Trading Commission", "Federal Communications Commission", "Department of Transportation"
# Trials that news reports document but no contract record shows: (vendor, agency): (start, source)
REPORTED_TRIALS = {(OA, HHS): ("2025-09-09", "hhs-chatgpt"), (AN, HHS): ("2025-12-03", "hhs-claude"), (OA, OPM): ("2025-09-19", "opm-rollout"), (CP, OPM): ("2025-09-19", "opm-rollout")}
# Reported halts: (vendor, agency): (date reported, source)
REPORTED_STOPS = {(AN, HHS): ("2026-02-28", "ban-fallout"), (AN, STA): ("2026-03-02", "ban-shed")}
# (vendor or None, agency or None, contract-id fragments, use-case rows, text, source keys). Shown on every page it matches.
NOTES = [
    (OA, HHS, [], [], "HHS made ChatGPT available to all employees in September 2025. It was the first agency to use OpenAI's $1 offer.", ["hhs-chatgpt", "onegov-review"]),
    (OA, HHS, [], [], "ChatGPT was still available to all HHS staff through that offer in August 2026. We found no paid contract since.", ["hhs-models"]),
    (AN, HHS, [], [], "HHS made Claude available to all staff in December 2025, while Anthropic was offering agencies a $1 deal.", ["hhs-claude"]),
    (AN, HHS, [], [], "HHS disabled Claude in February 2026 after the White House told agencies to stop using it.", ["ban-fallout"]),
    (AN, HHS, ["7571TE27C0000"], [], "HHS said it would sign a six-month contract without competition, to keep Claude running when the $1 deal expired on October 31, 2026. The three contracts signed October 27 fit that description. Contracting experts questioned the lack of competition.", ["hhs-bridge", "hhs-bridge-2"]),
    (OA, OPM, [], [], "OPM gave its workforce ChatGPT in September 2025 through GSA's discounted deal.", ["opm-rollout"]),
    (CP, OPM, [], [], "OPM added Copilot to its existing Microsoft subscription at no cost in September 2025. Its contract records would not show that.", ["opm-rollout"]),
    (AN, OPM, [], [], "OPM stopped using Claude shortly after the February 2026 directive.", ["ban-uses"]),
    (AN, TRE, [], [], "Treasury ended its use of Claude in March 2026. About 100 engineers had used it for coding. They moved to OpenAI's Codex and Google's Gemini, and were testing Grok.", ["ban-shed", "ban-uses"]),
    (AN, STA, ["19PCRD26K4661"], [], "State removed Claude from its internal chatbot after the February 2026 directive and switched to an OpenAI model.", ["ban-state", "ban-shed"]),
    (AN, DHS, [], [], "The Secret Service removed Claude from its coding tools after the February 2026 directive.", ["ban-secret-service"]),
    (AN, NASA, [], [2305, 2591], "After the February 2026 directive, NASA said it would meet the deadline to phase out Claude, which two of its chatbots used.", ["ban-uses"]),
    (AN, DOC, [], [272], "The International Trade Administration said in March 2026 that it no longer uses Claude.", ["ban-uses"]),
    (AN, CFTC, ["9523ZY27F0005"], [], "The CFTC said it chose Claude without competition because no other product met all its needs. It put the ceiling at about $9.5 million, with $150,000 funded first.", ["cftc"]),
    (AN, FCC, ["273FCC26F0024"], [], "The FCC canceled this order 12 days after the White House told agencies to stop using Claude. The record does not give a reason.", ["ban"]),
    (AN, FCC, ["273FCC27F0012"], [], "This order followed GSA's new usage-based price for Claude, announced October 27, 2026.", ["claude-pricing"]),
    (OA, FCC, ["273FCC27F0001"], [], "This order followed GSA's new usage-based price for ChatGPT, which began October 1, 2026.", ["gsa-openai-2026"]),
    (GO, FCC, ["273FCC26F0038"], [], "GSA's price for Gemini was $0.47 per agency, now extended to February 28, 2027.", ["gemini-extension", "gsa-google-2025"]),
    (AN, DOD, [], [], "A federal appeals court ruled on September 25, 2026 that the Pentagon may bar Claude from its own work.", ["dod-ruling", "dod-ruling-law"]),
    (AN, DOE, [], [], "Energy's top IT official said in 2026 that &ldquo;everybody wants&rdquo; Claude, and that the department first bought it in 2024. We found no 2024 contract that names it.", ["ban-responses"]),
    (AN, None, [], [], "On August 27, 2026 a federal judge ruled that the February directive and one of the Pentagon's two designations were unlawful retaliation.", ["ban-ruling"]),
    (GO, DOT, [], [], "Transportation chose Google Workspace under a five-year, $89 million contract. It is not in our totals because no record we found for it names Gemini.", ["onegov-review"]),
    (OA, TRE, ["2099AC26F00014"], [], "Carahsoft, the seller here, lists &ldquo;Advanced Model Unit&rdquo; packs as an add-on to ChatGPT Enterprise, under the code CHATGPTAMU.", ["chatgpt-guide"]),
]
# (seller name, text, source keys). Shown on the seller's page.
SELLER_NOTES = [
    ("Carahsoft", "FedScoop reports that Carahsoft is the exclusive reseller of Claude for Government.", ["cftc"]),
    ("Carahsoft", "GSA signed its $1 ChatGPT and Claude deals through Carahsoft, not with OpenAI or Anthropic directly. A competitor, Ask Sage, protested.", ["protest"]),
    ("Carahsoft", "The FBI searched Carahsoft's headquarters in September 2024. The company said the search was part of an investigation into a company it had done business with in the past.", ["carahsoft-raid", "carahsoft-raid-2"]),
    ("Carahsoft", "Separately, the Justice Department has been examining in a civil case whether Carahsoft conspired with others to rig bids and inflate prices. Carahsoft said it was cooperating. It is not known whether the search was related, and we found no charges or outcome.", ["carahsoft-raid"]),
    ("Ask Sage", "Ask Sage sells its own platform, which gives access to several AI models. It protested GSA's $1 deals for ChatGPT and Claude in August 2025.", ["protest"]),
]
