import re
from typing import List, Optional, Dict, Any

INDUSTRY_RULES = [
    (
        "Finance & Banking",
        [
            r"\b(finance|financial|fintech|banking|bank|banks|payment|payments|pay|payouts?|lending|loans?)\b",
            r"\b(credit|credit card|debit|investment|investing|investor|wealth|wealth management|asset management)\b",
            r"\b(insurance|insurtech|assurance|underwriting|broker|brokerage|trading|forex|securities|equity)\b",
            r"\b(paypal|stripe|square|block|revolut|klarna|sofi|robinhood|affirm|checkout\.com|adyen)\b",
            r"\b(mastercard|visa|amex|american express|discover|jpmorgan|chase|citi|citigroup|wells fargo)\b",
            r"\b(bank of america|barclays|hsbc|santander|bnp paribas|ubs|credit suisse|deutsche bank|standard chartered|state farm)\b",
            r"\.(bank|finance|insurance)$"
        ]
    ),
    (
        "Crypto & Web3",
        [
            r"\b(crypto|cryptocurrency|bitcoin|btc|ethereum|eth|blockchain|web3|defi|nft|nfts|dex|dao)\b",
            r"\b(token|tokens|solana|polygon|binance|coinbase|kraken|bitfinex|kucoin|bybit|okx|gemini)\b",
            r"\b(ledger|trezor|metamask|phantom|trust wallet|uniswap|sushiswap|aave|makerdao|compound)\b",
            r"\b(smart contract|mining|staking|yield|stablecoin|usdt|usdc|tether)\b"
        ]
    ),
    (
        "Agriculture & Food",
        [
            r"\b(agri|agric|agriculture|agricultural|agro|farming|crops?|grain|livestock|dairy|cattle|poultry)\b",
            r"\b(?<!state )farm(?! credit)\b",
            r"\b(food|beverage|beverages|drinks?|bakery|brewing|brewery|beer|wine|spirits|distillery)\b",
            r"\b(fertilizer|seed|seeds|pesticide|tractor|harvest|harvester|agritech|agtech)\b",
            r"\b(deere|john deere|syngenta|bayer|cargill|nestle|pepsi|pepsico|coca[- ]cola|kellogg|danone|tyson|heineken|ab[- ]inbev|general mills|mondelez|kraft|heinz)\b",
            r"\b(restaurant|cafe|coffee|starbucks|mcdonalds?|subway|dominos?|burger king)\b"
        ]
    ),
    (
        "Healthcare & Pharma",
        [
            r"\b(health|healthcare|medical|medicine|clinic|clinical|hospital|hospitals|patient|doctor|physician)\b",
            r"\b(pharma|pharmacy|pharmaceutical|pharmaceuticals|biotech|biotechnology|therapeutics|drugs?)\b",
            r"\b(telehealth|telemedicine|dental|diagnostics|genomics|pathology|vaccine|vaccines|nursing|care)\b",
            r"\b(pfizer|moderna|novartis|roche|johnson & johnson|j&j|merck|astrazeneca|sanofi|gsk|glaxosmithkline|abbvie|eli lilly|bms|amgen|gilead)\b"
        ]
    ),
    (
        "Government & Defense",
        [
            r"\b(government|gov|federal|ministry|minister|municipality|municipal|city of|state of|county of)\b",
            r"\b(defense|defence|military|army|navy|air force|marines|pentagon|dod|dhs|fbi|cia|nsa|interpol)\b",
            r"\b(police|public safety|emergency|parliament|congress|senate|customs|border|tax authority|irs)\b",
            r"\.(gov|mil|gob|gouv|gov\.[a-z]{2})$"
        ]
    ),
    (
        "Automotive & Logistics",
        [
            r"\b(auto|automotive|automobile|automobiles|car|cars|vehicle|vehicles|motor|motors|truck|trucks)\b",
            r"\b(transport|transportation|transit|logistics|freight|cargo|shipping|courier|delivery)\b",
            r"\b(airline|airlines|aviation|airport|airways|flight|rail|railway|train|maritime|fleet)\b",
            r"\b(tesla|ford|gm|general motors|toyota|honda|bmw|mercedes|audi|volkswagen|vw|volvo|hyundai|kia|nissan|stellantis|porsche|ferrari)\b",
            r"\b(uber|lyft|grab|didi|bolt|fedex|ups|dhl|maersk|usps)\b"
        ]
    ),
    (
        "E-Commerce & Retail",
        [
            r"\b(ecommerce|e-commerce|retail|retailer|shop|shopping|store|stores|marketplace|mall)\b",
            r"\b(fashion|apparel|clothing|shoes|footwear|cosmetics|beauty|jewelry|luxury|luxury goods)\b",
            r"\b(supermarket|groceries|grocery|merchandise|consumer goods|fmcg)\b",
            r"\b(amazon|walmart|target|ebay|shopify|etsy|aliexpress|alibaba|zalando|shein|temu|best buy|home depot|ikea|costco|rakuten)\b"
        ]
    ),
    (
        "Media & Entertainment",
        [
            r"\b(media|entertainment|news|press|journalism|magazine|publishing|broadcast|broadcasting)\b",
            r"\b(music|audio|podcast|podcasts|streaming|video|tv|television|film|movie|movies|cinema)\b",
            r"\b(game|games|gaming|esports|video games|playstation|xbox|nintendo|epic games|steam|ubisoft|ea sports)\b",
            r"\b(netflix|spotify|disney|warner|paramount|universal|sony music|tiktok|youtube|twitch)\b"
        ]
    ),
    (
        "Telecommunications",
        [
            r"\b(telecom|telecoms|telecommunications|cellular|broadband|carrier|carriers|isp|fiber|wireless)\b",
            r"\b(at&t|verizon|t-mobile|vodafone|orange|telefonica|telstra|bt group|comcast|charter|spectrum|bell|rogers)\b"
        ]
    ),
    (
        "Education & Research",
        [
            r"\b(education|educational|edtech|university|universities|college|colleges|school|schools|academy|campus)\b",
            r"\b(student|students|faculty|academic|learning|elearning|e-learning|curriculum|research lab|institute)\b",
            r"\b(harvard|mit|stanford|oxford|cambridge|berkeley|yale|princeton|columbia)\b",
            r"\.(edu|ac\.[a-z]{2}|edu\.[a-z]{2})$"
        ]
    ),
    (
        "Energy & Utilities",
        [
            r"\b(energy|power|utility|utilities|electricity|electric|grid|water|gas|natural gas)\b",
            r"\b(oil|petroleum|fuel|solar|wind|renewable|clean energy|nuclear|pipeline)\b",
            r"\b(bp|shell|chevron|exxon|totalenergies|eni|equinor|enel|edf|iberdrola)\b"
        ]
    ),
    (
        "Technology & SaaS",
        [
            r"\b(software|tech|technology|saas|cloud|devops|security|cybersecurity|infosec|hosting|developer)\b",
            r"\b(ai|artificial intelligence|machine learning|data|analytics|api|database|infra|infrastructure)\b",
            r"\b(google|microsoft|apple|meta|github|gitlab|atlassian|slack|salesforce|oracle|ibm|cisco|intel|amd|nvidia|adobe)\b"
        ]
    )
]

# Compile patterns for fast matching
COMPILED_RULES = [
    (category, [re.compile(p, re.IGNORECASE) for p in patterns])
    for category, patterns in INDUSTRY_RULES
]

def classify_program_industry(
    name: str,
    handle: str = "",
    url: str = "",
    platform: str = "",
    raw_industry: Optional[str] = None,
    targets: Optional[List[str]] = None,
    description: str = ""
) -> str:
    # 1. Normalize explicit platform industry if available
    if raw_industry:
        raw_lower = raw_industry.lower()
        if any(w in raw_lower for w in ["agri", "farm", "crop", "food"]):
            return "Agriculture & Food"
        if any(w in raw_lower for w in ["crypto", "blockchain", "web3", "defi"]):
            return "Crypto & Web3"
        if any(w in raw_lower for w in ["finance", "bank", "pay", "insurance", "assurance"]):
            return "Finance & Banking"
        if any(w in raw_lower for w in ["health", "medical", "pharma", "biotech"]):
            return "Healthcare & Life Sciences"
        if any(w in raw_lower for w in ["gov", "defense", "military", "public"]):
            return "Government & Defense"
        if any(w in raw_lower for w in ["auto", "transport", "logistics", "airline"]):
            return "Automotive & Logistics"
        if any(w in raw_lower for w in ["retail", "ecommerce", "e-commerce", "shop"]):
            return "E-Commerce & Retail"
        if any(w in raw_lower for w in ["media", "entertainment", "game", "gaming"]):
            return "Media & Entertainment"
        if any(w in raw_lower for w in ["telecom", "wireless"]):
            return "Telecommunications"
        if any(w in raw_lower for w in ["edu", "academic", "university"]):
            return "Education & Research"
        if any(w in raw_lower for w in ["energy", "utility", "power"]):
            return "Energy & Utilities"
        if any(w in raw_lower for w in ["software", "cloud", "tech", "computer"]):
            return "Technology & SaaS"

    # 2. Match against program metadata text
    search_text = f"{name} {handle} {url} {description} {' '.join(targets or [])}"

    for category, patterns in COMPILED_RULES:
        for pat in patterns:
            if pat.search(search_text):
                return category

    # Default fallback
    return "Technology & SaaS"
